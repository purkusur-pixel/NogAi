"""Ubuntu/Debian paketi: deb_yap.py <derle.py çıktısı> <çıktı.deb>   (dpkg-deb ister)

Uygulama /opt/nogai-studio klasörüne, komut /usr/bin/nogai-studio adına kurulur. Kullanıcı verisi ~/.config/NogAi Studio altındadır, pakete dahil değildir.
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
from derle import AD, SURUM

kaynak, cikti = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
ISTER = ("ca-certificates, fonts-dejavu-core, libasound2t64 | libasound2 (>= 1.0.17), libatk-bridge2.0-0, libatk1.0-0, libatspi2.0-0, libc6 (>= 2.35), libcairo2, libcurl3-gnutls | libcurl4, libdbus-1-3, libexpat1, libgbm1, "
         "libgl1, libglib2.0-0, libgtk-3-0, libnspr4, libnss3, libpango-1.0-0, libsecret-1-0, libstdc++6, libudev1, libx11-6, libxcb1, libxcomposite1, libxdamage1, libxext6, libxfixes3, libxkbcommon0, libxkbfile1, libxrandr2, xdg-utils")
MASAUSTU = f"""[Desktop Entry]
Name={AD}
Comment=Türkçe yapay zekâ ajanı
GenericName=Yapay zekâ ajanı
Exec=/opt/nogai-studio/nogai-studio %F
Icon=nogai-studio
Type=Application
StartupNotify=true
StartupWMClass=nogai-studio
Categories=Development;Office;Utility;
MimeType=application/x-evrenskill;x-scheme-handler/nogai-studio;
Keywords=nogai;evren;ajan;yapay zeka;
"""
# nogai-studio:// adresi --open-url ister; dosya açan satırla karışmasın diye ayrı girdidedir.
ADRES = f"""[Desktop Entry]
Name={AD} (bağlantı)
Exec=/opt/nogai-studio/nogai-studio --open-url %U
Icon=nogai-studio
Type=Application
NoDisplay=true
StartupWMClass=nogai-studio
MimeType=x-scheme-handler/nogai-studio;
"""
MIME = """<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/x-evrenskill"><comment>NogAi skill paketi</comment><glob pattern="*.evrenskill"/></mime-type>
</mime-info>
"""
# Python dosyaları kurulumda bir kez derlenir; uygulama salt okunur klasöre yazamadığı için yoksa her açılış yavaş olur.
POSTINST = """#!/bin/sh
set -e
if [ "$1" = configure ]; then
  chown root:root /opt/nogai-studio/chrome-sandbox
  chmod 4755 /opt/nogai-studio/chrome-sandbox
  for p in python rag; do
    [ -x /opt/nogai-studio/$p/bin/python3 ] && /opt/nogai-studio/$p/bin/python3 -I -m compileall -q -j 0 /opt/nogai-studio/$p/lib/python3.13 >/dev/null 2>&1 || true
  done
fi
"""
PRERM = """#!/bin/sh
set -e
find /opt/nogai-studio/python /opt/nogai-studio/rag -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
"""

with tempfile.TemporaryDirectory(dir=cikti.parent) as g:
    k = Path(g) / "paket"; k.mkdir(mode=0o755)
    (k / "opt").mkdir(); subprocess.run(["cp", "-al", str(kaynak), str(k / "opt/nogai-studio")], check=True)
    def yaz(yol, metin, izin=0o644):
        f = k / yol; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(metin, encoding="utf8"); f.chmod(izin)
    yaz("usr/share/applications/nogai-studio.desktop", MASAUSTU.replace("x-scheme-handler/nogai-studio;", ""))
    yaz("usr/share/applications/nogai-studio-url-handler.desktop", ADRES)
    yaz("usr/share/mime/packages/nogai-studio.xml", MIME)
    for boy in (512,):
        d = k / f"usr/share/icons/hicolor/{boy}x{boy}/apps"; d.mkdir(parents=True); shutil.copy(kaynak / "resources/app/resources/linux/code.png", d / "nogai-studio.png")
    d = k / "usr/share/icons/hicolor/scalable/apps"; d.mkdir(parents=True); shutil.copy(kaynak / "resources/app/extensions/evren-ajan/media/logo.svg", d / "nogai-studio.svg")
    (k / "usr/bin").mkdir(parents=True); os.symlink("/opt/nogai-studio/bin/nogai", k / "usr/bin/nogai-studio")
    yaz("usr/share/doc/nogai-studio/copyright", f"{AD}, MIT lisanslıdır; VSCodium (MIT) tabanından hazırlanmıştır.\nLisans metinleri: /opt/nogai-studio/resources/app/LICENSE.txt, /opt/nogai-studio/LICENSES.chromium.html\nve /opt/nogai-studio/python/lib/python3.13/site-packages/*.dist-info klasörleri.\n")
    boyut = int(subprocess.run(["du", "-sk", "--apparent-size", str(k)], capture_output=True, text=True, check=True).stdout.split()[0])
    yaz("DEBIAN/control", f"Package: nogai-studio\nVersion: {SURUM}\nArchitecture: amd64\nMaintainer: NogAi Studio <noreply@nogai.invalid>\nInstalled-Size: {boyut}\nDepends: {ISTER}\nReplaces: evren-studio\nConflicts: evren-studio\nProvides: evren-studio\n"
        "Recommends: git, gnome-keyring, espeak-ng, tesseract-ocr, tesseract-ocr-tur\nSuggests: libreoffice, ffmpeg, cron\nSection: devel\nPriority: optional\n"
        f"Description: {AD}\n Belge, veri, akademik arama ve kod işlerini yapan Türkçe yapay zekâ ajanı.\n")
    yaz("DEBIAN/postinst", POSTINST, 0o755); yaz("DEBIAN/prerm", PRERM, 0o755)
    subprocess.run(["chmod", "-R", "go-w,a+rX", str(k)], check=True)
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", *sys.argv[3:], "-b", str(k), str(cikti)], check=True)
print("Hazır:", cikti)
