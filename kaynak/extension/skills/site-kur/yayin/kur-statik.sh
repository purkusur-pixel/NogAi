#!/usr/bin/env bash
# @@AD@@ sitesinin dosyalarını yerleştirir. Kullanım: sudo ./kur.sh
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "sudo ile çalıştırın: sudo ./kur.sh"; exit 1; }
KOK="/opt/@@AD@@"
rm -rf "$KOK.yeni"
cp -r uygulama "$KOK.yeni"
if [ -d "$KOK" ]; then rm -rf "$KOK.eski"; mv "$KOK" "$KOK.eski"; fi
mv "$KOK.yeni" "$KOK"
chmod -R a+rX "$KOK"
echo "Dosyalar $KOK içinde. Dışarı açmak için YAYINLAMA.md içindeki Caddy adımı."
