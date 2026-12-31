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
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
PKG = json.loads((KOK / "kaynak/extension/package.json").read_text(encoding="utf-8"))
SURUM = PKG["version"]
ETIKET = f"v{SURUM}"
DEPO = "purkusur-pixel/NogAi"

SURUM_NOTU = f"""### Yeni

- **256-Bit Sıfır-Sızıntılı P2P Telefon Senkronizasyonu ve Karekod Eşleştirme:** **Ayarlar > Telefon (P2P)** sayfasından karekod oluşturup [nogai.com.tr](https://nogai.com.tr) PWA ekranından okutarak bilgisayarınızı telefonunuzla yönetin. 256-bit anahtar yalnızca PC kasasında ve telefonunuzda durur; P2P açıldığı saniye sunucu devreden çıkar.
- **Üst çubukta telefon kontrolü güvenlik bildirimi:** Eşli telefon varken üst başlık çubuğunda her zaman kırmızı bildirim ("Bu NogAi telefon tarafından da kontrol ediliyor") görünür; kendi eşliğiniz değilse tek tıkla **Bağlantıyı Kopar** diyebilirsiniz.
- **Dosya bazlı artımlı güncelleme:** NogAi Studio içinden **Güncelleme al** dediğinizde tüm proje/kurulum silinip yeniden yüklenmez; yalnızca değişen dosyalar (`NogAiStudio-Fark-{SURUM}.zip`) yerinde güncellenir.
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


def depo_paketle(fark_ozet: str) -> tuple[Path, str]:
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
    (KOK / "uygulama.json").write_text(json.dumps(uyg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Depo dosyalarını topla (git-tracked depo dosyaları + yeni kaynak.zip)
    kaynak_bytes = kaynak_zip_uret()
    depo_dosyalar = [
        ".github/pull_request_template.md",
        ".github/workflows/denetle.yml",
        ".github/workflows/katalog.yml",
        ".github/workflows/kaynak.yml",
        ".gitignore",
        "GUNCELLEME-NOTLARI.md",
        "LICENSE",
        "README.md",
        "araclar/katalog.py",
        "araclar/surum_paketle.py",
        "simge.png",
    ]
    for klasor in ("gorseller", "paketler"):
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


def bat_guncelle(depo_ozet: str, fark_ozet: str) -> None:
    bat_yol = KOK / "NogAi-Yukle.bat"
    metin = bat_yol.read_text(encoding="utf-8")
    metin = re.sub(r"\$Depo = '[^']+'; \$Surum = '[^']+'; \$Etiket = \"v\$Surum\"",
                   f"$Depo = '{DEPO}'; $Surum = '{SURUM}'; $Etiket = \"v$Surum\"", metin)
    metin = re.sub(r"\$ZipOzet = '[0-9a-f]{64}'", f"$ZipOzet = '{depo_ozet}'", metin)

    # Kurulum tablosu: Artımlı fark paketi zorunlu; tam kurulum dosyaları varsa (opsiyonel) ayrıca yüklenir.
    yeni_kurulum = f"""$Kurulum = [ordered]@{{
  'NogAiStudio-Fark-{SURUM}.zip' = '{fark_ozet}'
}}"""
    metin = re.sub(r"\$Kurulum = \[ordered\]@\{[\s\S]*?\}", yeni_kurulum, metin, count=1)
    metin = metin.replace(
        "Baslik '4/5  Kurulum dosyaları (toplam yaklaşık 2,2 GB, pencereyi kapatmayın)'",
        f"Baslik '4/5  Sürüm {SURUM} artımlı güncelleme paketi (NogAiStudio-Fark-{SURUM}.zip)'",
    )
    bat_yol.write_text(metin, encoding="utf-8")
    print(f"[tamam] NogAi-Yukle.bat v{SURUM} için güncellendi.")


if __name__ == "__main__":
    sunucu_paketle()
    _, fark_ozet = fark_paketle()
    _, depo_ozet = depo_paketle(fark_ozet)
    bat_guncelle(depo_ozet, fark_ozet)
