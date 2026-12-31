"""NogAi Studio 1.20.0 sürüm paketleyici:
1. nogai-sunucu.zip (nogai.com.tr Oracle Linux 9.8 aarch64 konteyner + PWA)
2. NogAiStudio-Fark-<surum>.zip (dosya bazlı artımlı güncelleme paketi)
3. NogAi-depo.zip (GitHub depo yükleme paketi + kaynak.zip + onceki.json)
4. uygulama.json + NogAi-Yukle.bat SHA-256 güncellemesi
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
PKG = json.loads((KOK / "kaynak/extension/package.json").read_text(encoding="utf-8"))
SURUM = PKG["version"]
ETIKET = f"v{SURUM}"
DEPO = "purkusur-pixel/NogAi"

SURUM_NOTU = f"""### Yeni

- **Antigravity Tam Kontrol MCP Köprüsü (`nogai-kontrol`):** **Ayarlar > Antigravity (MCP)** sayfasından tek tıkla Antigravity'ye ekleyin; NogAi Studio'nun sohbetlerini, ajanını, onaylarını, Turbo kipini, 55+ skill'ini, model/API ayarlarını, projelerini, güncellemelerini ve canlı JS/VS Code API otomasyonunu (`nogai_kod_calistir`) kodla %100 kontrol edin.
- **Çevrimdışı MCP & Python SDK (`araclar/nogai_kontrol.py`):** NogAi Studio kapalıyken bile MCP sunucusu yanıt verir, gerektiğinde uygulamayı otomatik başlatır ve 127.0.0.1 üzerinde 256-bit Bearer korumalı köprüye bağlanır.
- **Dosya bazlı artımlı güncelleme (`NogAiStudio-Fark-{SURUM}.zip`):** Yalnızca değişen dosyalar yerinde güncellenir; ayarlar, anahtarlar ve sohbetler korunur.
"""


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_blob_sha(b: bytes) -> str:
    return hashlib.sha1(f"blob {len(b)}\0".encode("ascii") + b).hexdigest()


def sunucu_paketle() -> Path:
    sunucu = KOK / "sunucu"
    shutil.copy2(KOK / "simge.png", sunucu / "public/simge.png")
    hedef = KOK / "nogai-sunucu.zip"
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(sunucu.rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(sunucu).as_posix()
            data = f.read_bytes()
            if rel.endswith((".sh", ".yml", ".js", ".css", ".html", ".webmanifest")) or f.name == "Dockerfile":
                data = data.replace(b"\r\n", b"\n")
            zi = zipfile.ZipInfo(f"nogai-sunucu/{rel}", date_time=(2026, 12, 31, 22, 30, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (0o755 if rel.endswith(".sh") else 0o644) << 16
            z.writestr(zi, data)
    print(f"[tamam] {hedef.name}: {hedef.stat().st_size:,} bayt | sha256={sha256_bytes(hedef.read_bytes())}")
    return hedef


def fark_paketle() -> tuple[Path, str]:
    ext = KOK / "kaynak/extension"
    hedef = KOK / f"NogAiStudio-Fark-{SURUM}.zip"
    manifest_dosyalar = {}
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(ext.rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(ext).as_posix()
            if "/__pycache__/" in f"/{rel}/" or rel.endswith(".pyc"):
                continue
            data = f.read_bytes()
            manifest_dosyalar[rel] = sha256_bytes(data)
            z.writestr(f"dosyalar/{rel}", data)
        manifest = {
            "surum": SURUM,
            "taban": "1.19.0",
            "dosyalar": manifest_dosyalar,
            "silinen": [],
        }
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    ozet = sha256_bytes(hedef.read_bytes())
    print(f"[tamam] {hedef.name}: {len(manifest_dosyalar)} dosya, {hedef.stat().st_size:,} bayt | sha256={ozet}")
    return hedef, ozet


def kaynak_zip_uret() -> bytes:
    buf = io.BytesIO()
    kaynak = KOK / "kaynak"
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(kaynak.rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(kaynak).as_posix()
            if "/__pycache__/" in f"/{rel}/" or rel.endswith(".pyc"):
                continue
            z.writestr(f"kaynak/{rel}", f.read_bytes())
    return buf.getvalue()


def fark_exe_uret(fark_zip: Path) -> tuple[Path | None, str]:
    """1.19.x kurulu Windows istemcilerinin 1.20.0'ı görüp artımlı güncelleyebilmesi için küçük .exe köprüsü."""
    csc = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    cs = KOK / "araclar/fark_exe.cs"
    if not csc.exists() or not cs.exists():
        return None, ""
    hedef = KOK / f"NogAiStudio-Guncelleme-1.19.0-{SURUM}.exe"
    subprocess.run([
        str(csc), "/nologo", "/optimize+", "/target:winexe",
        f"/out:{hedef}",
        "/r:System.IO.Compression.dll",
        f"/res:{fark_zip},fark.zip",
        str(cs),
    ], check=True)
    ozet = sha256_bytes(hedef.read_bytes())
    print(f"[tamam] {hedef.name}: {hedef.stat().st_size:,} bayt | sha256={ozet}")
    return hedef, ozet


def depo_paketle(fark_ozet: str, exe_ad: str = "", exe_ozet: str = "") -> tuple[Path, str]:
    eski_zip = KOK / "NogAi-depo.zip"
    onceki: dict[str, list[str]] = {}
    if eski_zip.exists():
        with zipfile.ZipFile(eski_zip, "r") as ez:
            if "onceki.json" in ez.namelist():
                onceki = json.loads(ez.read("onceki.json").decode("utf-8"))
            # Önceki paketteki NogAi/* dosyalarının blob SHA-1 özetlerini de onceki'ye ekle
            for e in ez.infolist():
                if e.filename.startswith("NogAi/") and not e.is_dir():
                    p = e.filename[6:]
                    h = git_blob_sha(ez.read(e.filename))
                    onceki.setdefault(p, [])
                    if h not in onceki[p]:
                        onceki[p].append(h)

    # uygulama.json güncelle
    uyg = json.loads((KOK / "uygulama.json").read_text(encoding="utf-8"))
    uyg["surum"] = SURUM
    uyg["notlar"] = SURUM_NOTU
    uyg["fark"] = {
        "dosya": f"https://github.com/{DEPO}/releases/download/{ETIKET}/NogAiStudio-Fark-{SURUM}.zip",
        "sha256": fark_ozet,
    }
    if exe_ad and exe_ozet:
        win_url = f"https://github.com/{DEPO}/releases/download/{ETIKET}/{exe_ad}"
        uyg["dosya"] = win_url
        uyg["sha256"] = exe_ozet
        uyg.setdefault("dosyalar", {})["win32-x64"] = {"dosya": win_url, "sha256": exe_ozet}
    (KOK / "uygulama.json").write_text(json.dumps(uyg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Depo dosyalarını topla (git-tracked depo dosyaları + yeni kaynak.zip)
    kaynak_bytes = kaynak_zip_uret()
    depo_dosyalar = [
        ".github/pull_request_template.md",
        ".github/workflows/denetle.yml",
        ".github/workflows/katalog.yml",
        ".github/workflows/kaynak.yml",
        ".github/workflows/tam-paket.yml",
        ".gitignore",
        "GUNCELLEME-NOTLARI.md",
        "LICENSE",
        "NogAi-Antigravity-Kur.bat",
        "README.md",
        "araclar/katalog.py",
        "araclar/nogai_kontrol.py",
        "araclar/nogai_mcp.js",
        "araclar/surum_paketle.py",
        "simge.png",
        "uygulama.json",
    ]
    for klasor in ("gorseller", "paketler", ".agents"):
        d = KOK / klasor
        if d.exists():
            for f in sorted(d.rglob("*")):
                if f.is_file():
                    depo_dosyalar.append(f.relative_to(KOK).as_posix())

    hedef = KOK / "NogAi-depo.zip"
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("onceki.json", json.dumps(onceki, ensure_ascii=False, indent=2) + "\n")
        z.writestr("surum-notu.md", SURUM_NOTU)
        z.writestr("NogAi/kaynak.zip", kaynak_bytes)
        for rel in sorted(set(depo_dosyalar)):
            p = KOK / rel
            if p.exists():
                z.writestr(f"NogAi/{rel}", p.read_bytes())
    ozet = sha256_bytes(hedef.read_bytes())
    print(f"[tamam] {hedef.name}: {hedef.stat().st_size:,} bayt | sha256={ozet}")
    return hedef, ozet


def bat_guncelle(depo_ozet: str, fark_ozet: str, exe_ad: str = "", exe_ozet: str = "") -> None:
    bat_yol = KOK / "NogAi-Yukle.bat"
    metin = bat_yol.read_text(encoding="utf-8")
    metin = re.sub(r"\$Depo = '[^']+'; \$Surum = '[^']+'; \$Etiket = \"v\$Surum\"",
                   f"$Depo = '{DEPO}'; $Surum = '{SURUM}'; $Etiket = \"v$Surum\"", metin)
    metin = re.sub(r"\$ZipOzet = '[0-9a-f]{64}'", f"$ZipOzet = '{depo_ozet}'", metin)

    satirlar = [f"  'NogAiStudio-Fark-{SURUM}.zip' = '{fark_ozet}'"]
    if exe_ad and exe_ozet:
        satirlar.append(f"  '{exe_ad}' = '{exe_ozet}'")
    yeni_kurulum = "$Kurulum = [ordered]@{\n" + "\n".join(satirlar) + "\n}"
    metin = re.sub(r"\$Kurulum = \[ordered\]@\{[\s\S]*?\}", yeni_kurulum, metin, count=1)
    bat_yol.write_text(metin, encoding="utf-8")
    print(f"[tamam] NogAi-Yukle.bat v{SURUM} için güncellendi.")


if __name__ == "__main__":
    sunucu_paketle()
    fark_zip, fark_ozet = fark_paketle()
    exe_yol, exe_ozet = fark_exe_uret(fark_zip)
    exe_ad = exe_yol.name if exe_yol else ""
    _, depo_ozet = depo_paketle(fark_ozet, exe_ad, exe_ozet)
    bat_guncelle(depo_ozet, fark_ozet, exe_ad, exe_ozet)
