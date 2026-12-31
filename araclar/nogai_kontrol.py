"""NogAi Studio Tam Kontrol Python SDK & CLI (Sıfır harici bağımlılık).

Hem doğrudan canlı 127.0.0.1 Bearer MCP köprüsüne bağlanır hem de NogAi Studio kapalıyken
başlatma, yamalama ve tüm 14 MCP aracını Python kodundan çağırma olanağı verir.

Örnek kullanım:
    from nogai_kontrol import NogAiClient

    nogai = NogAiClient()
    print(nogai.durum())
    nogai.baslat()
    sonuc = nogai.sohbet_gonder("Merhaba, açık klasördeki dosyaları özetle", yeni_sohbet=True, turbo=True)
    print(sonuc["yanit"])
    ozel = nogai.kod_calistir("return { surum: o.context.extension.packageJSON.version, klasor: o.kok() };")
    print(ozel)
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

KOK = Path(__file__).resolve().parent.parent
MCP_JS = KOK / "araclar" / "nogai_mcp.js"


def depo_bul() -> Path:
    if os.environ.get("NOGAI_DEPO"):
        return Path(os.environ["NOGAI_DEPO"])
    if os.environ.get("NOGAI_BAGLANTI"):
        return Path(os.environ["NOGAI_BAGLANTI"]).parent
    ev = Path.home()
    if sys.platform == "win32":
        taban = Path(os.environ.get("APPDATA", ev / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        taban = ev / "Library" / "Application Support"
    else:
        taban = Path(os.environ.get("XDG_CONFIG_HOME", ev / ".config"))

    nogai_u = taban / "NogAi Studio" / "User"
    evren_u = taban / "Evren Studio" / "User"
    sira = [evren_u, nogai_u] if (not nogai_u.exists() and evren_u.exists()) else [nogai_u, evren_u]
    adaylar = [u / "globalStorage" / "evren.evren-ajan" for u in sira]
    for a in adaylar:
        if (a / "antigravity-mcp.json").exists():
            return a
    for a in adaylar:
        if a.exists():
            return a
    return adaylar[0]


class NogAiClient:
    """NogAi Studio'yu Python kodundan tamamen yöneten istemci."""

    def __init__(self, depo: str | Path | None = None, zaman_asimi: int = 300) -> None:
        self.depo = Path(depo) if depo else depo_bul()
        self.zaman_asimi = zaman_asimi

    def baglanti_bilgisi(self) -> dict[str, Any] | None:
        dosya = Path(os.environ.get("NOGAI_BAGLANTI") or (self.depo / "antigravity-mcp.json"))
        if not dosya.exists():
            return None
        try:
            veri = json.loads(dosya.read_text(encoding="utf-8"))
            if veri.get("adres") and len(veri.get("belirtec", "")) == 64:
                return veri
        except Exception:
            return None
        return None

    def _canli_cagir(self, arac: str, girdi: dict[str, Any]) -> Any:
        bilgi = self.baglanti_bilgisi()
        if not bilgi:
            raise ConnectionError("Canlı NogAi MCP köprüsü açık değil.")
        govde = json.dumps({
            "jsonrpc": "2.0",
            "id": int(time.time() * 1000),
            "method": "tools/call",
            "params": {"name": arac, "arguments": girdi},
        }).encode("utf-8")
        istek = urllib.request.Request(
            bilgi["adres"],
            data=govde,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {bilgi['belirtec']}",
            },
        )
        with urllib.request.urlopen(istek, timeout=self.zaman_asimi) as yanit:
            ham = yanit.read().decode("utf-8")
            ct = yanit.headers.get("Content-Type", "")
            if "event-stream" in ct:
                satirlar = [s[6:] for s in ham.splitlines() if s.startswith("data: ")]
                veri = json.loads(satirlar[-1])
            else:
                veri = json.loads(ham)
        if "error" in veri:
            raise RuntimeError(veri["error"].get("message", str(veri["error"])))
        sonuc = veri.get("result", {})
        metin = (sonuc.get("content") or [{}])[0].get("text", "")
        if sonuc.get("isError"):
            raise RuntimeError(metin)
        try:
            return json.loads(metin)
        except Exception:
            return metin

    def _node_komutu(self, env: dict[str, str]) -> str:
        node = shutil.which("node")
        if node:
            return node
        if sys.platform == "win32":
            lad = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
            for ad in ("NogAi Studio", "Evren Studio"):
                exe = lad / "Programs" / ad / f"{ad}.exe"
                if exe.exists():
                    env["ELECTRON_RUN_AS_NODE"] = "1"
                    return str(exe)
        elif sys.platform == "darwin":
            exe = Path("/Applications/NogAi Studio.app/Contents/MacOS/Electron")
            if exe.exists():
                env["ELECTRON_RUN_AS_NODE"] = "1"
                return str(exe)
        else:
            for p in ("/usr/share/nogai-studio/nogai", "/opt/nogai-studio/nogai"):
                if Path(p).exists():
                    env["ELECTRON_RUN_AS_NODE"] = "1"
                    return p
        raise FileNotFoundError("Node.js veya kurulu NogAi Studio çalışma zamanı bulunamadı.")

    def _stdio_cagir(self, arac: str, girdi: dict[str, Any]) -> Any:
        env = os.environ.copy()
        env["NOGAI_DEPO"] = str(self.depo)
        env["NOGAI_KAYNAK_KOK"] = str(KOK)
        komut = self._node_komutu(env)
        mesaj = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": arac, "arguments": girdi},
        }) + "\n"
        r = subprocess.run(
            [komut, str(MCP_JS)],
            input=mesaj,
            text=True,
            encoding="utf-8",
            capture_output=True,
            env=env,
            timeout=self.zaman_asimi,
            check=False,
        )
        for satir in reversed(r.stdout.splitlines()):
            satir = satir.strip()
            if not satir.startswith("{"):
                continue
            veri = json.loads(satir)
            sonuc = veri.get("result", {})
            metin = (sonuc.get("content") or [{}])[0].get("text", "")
            if sonuc.get("isError"):
                raise RuntimeError(metin)
            try:
                return json.loads(metin)
            except Exception:
                return metin
        raise RuntimeError(f"MCP yanıtı alınamadı: {r.stderr.strip() or r.stdout.strip()}")

    def cagir(self, arac: str, **girdi: Any) -> Any:
        """Herhangi bir `nogai_*` MCP aracını çağırır (canlı köprü varsa hızlı HTTP, yoksa stdio yedekli)."""
        ozel = (arac == "nogai_uygulama_yonet" and girdi.get("eylem") in ("baslat", "kurulu_yamala")) or (
            arac == "nogai_guncelleme" and girdi.get("eylem") == "surum_paketle"
        )
        if not ozel:
            try:
                return self._canli_cagir(arac, girdi)
            except (ConnectionError, urllib.error.URLError):
                pass
        return self._stdio_cagir(arac, girdi)

    # ---- Ergonomik kısayol metotları ----
    def durum(self, ayrinti: bool = True) -> dict[str, Any]:
        return self.cagir("nogai_durum", ayrinti=ayrinti)

    def baslat(self, klasor: str | None = None, bekle_sn: int = 25) -> dict[str, Any]:
        return self.cagir("nogai_uygulama_yonet", eylem="baslat", **({"klasor": klasor} if klasor else {}), bekle_sn=bekle_sn)

    def kurulu_yamala(self) -> dict[str, Any]:
        return self.cagir("nogai_uygulama_yonet", eylem="kurulu_yamala")

    def yeniden_yukle(self) -> dict[str, Any]:
        return self.cagir("nogai_uygulama_yonet", eylem="yeniden_yukle")

    def kapat(self) -> dict[str, Any]:
        return self.cagir("nogai_uygulama_yonet", eylem="kapat")

    def sohbet_listele(self, arama: str = "", klasor: str = "", adet: int = 30) -> dict[str, Any]:
        return self.cagir("nogai_sohbet_listele", arama=arama, klasor=klasor, adet=adet)

    def sohbet_oku(self, sohbet_id: str = "", markdown: bool = False) -> Any:
        return self.cagir("nogai_sohbet_oku", **({"id": sohbet_id} if sohbet_id else {}), markdown=markdown)

    def sohbet_gonder(self, metin: str, **secenekler: Any) -> dict[str, Any]:
        return self.cagir("nogai_sohbet_gonder", metin=metin, **secenekler)

    def durdur(self) -> dict[str, Any]:
        return self.cagir("nogai_sohbet_yonet", eylem="durdur")

    def turbo(self, acik: bool = True) -> dict[str, Any]:
        return self.cagir("nogai_onay_yonet", eylem="turbo", acik=acik)

    def onay_ver(self, onay_id: str = "hepsi", izin: bool = True, not_metni: str = "") -> dict[str, Any]:
        return self.cagir("nogai_onay_yonet", eylem="yanitla", id=onay_id, izin=izin, **({"not": not_metni} if not_metni else {}))

    def arac_calistir(self, arac_adi: str, girdi: dict[str, Any] | None = None, **ek: Any) -> Any:
        return self.cagir("nogai_arac_calistir", arac=arac_adi, girdi=girdi or {}, **ek)

    def skill_yonet(self, eylem: str, **ek: Any) -> Any:
        return self.cagir("nogai_skill_yonet", eylem=eylem, **ek)

    def ayar_ve_model(self, eylem: str = "oku", **ek: Any) -> Any:
        return self.cagir("nogai_ayar_ve_model", eylem=eylem, **ek)

    def kod_calistir(self, js_kodu: str, parametreler: dict[str, Any] | None = None) -> Any:
        return self.cagir("nogai_kod_calistir", tur="js", kod=js_kodu, parametreler=parametreler or {})

    def vscode_komut(self, komut: str, *argumanlar: Any) -> Any:
        return self.cagir("nogai_kod_calistir", tur="vscode_komut", komut=komut, argumanlar=list(argumanlar))

    def guncelleme(self, eylem: str = "denetle", **ek: Any) -> Any:
        return self.cagir("nogai_guncelleme", eylem=eylem, **ek)


def main() -> int:
    p = argparse.ArgumentParser(description="NogAi Studio Tam Kontrol CLI")
    p.add_argument("arac", nargs="?", default="nogai_durum", help="Çağrılacak MCP aracı (ör. nogai_durum, nogai_sohbet_gonder)")
    p.add_argument("json_girdi", nargs="?", default="{}", help="JSON biçiminde araç parametreleri")
    args = p.parse_args()
    istemci = NogAiClient()
    sonuc = istemci.cagir(args.arac, **json.loads(args.json_girdi))
    if isinstance(sonuc, str):
        print(sonuc)
    else:
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
