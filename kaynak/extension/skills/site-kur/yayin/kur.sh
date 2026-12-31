#!/usr/bin/env bash
# @@AD@@ sitesini kurar veya günceller. Kullanım: sudo ./kur.sh
# Var olan ayar dosyasına ve verilere dokunmaz.
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "sudo ile çalıştırın: sudo ./kur.sh"; exit 1; }

AD="@@AD@@"
KOK="/opt/$AD"
VERI="/var/lib/$AD"
ENV="/etc/$AD.env"
TEK="@@TEK@@"

id -u "$AD" >/dev/null 2>&1 || useradd --system --home-dir "$VERI" --shell /usr/sbin/nologin "$AD"
install -d -o "$AD" -g "$AD" -m 750 "$VERI"

if [ ! -f "$ENV" ]; then
  ( umask 077
    { echo "GIZLI_ANAHTAR=$(head -c 48 /dev/urandom | base64 | tr -d '\n/+=')"
      echo "IZINLI_ADRESLER=@@ALAN@@,localhost,127.0.0.1"
      echo "HTTPS_ZORUNLU=1"; } > "$ENV" )
  echo "Ayar dosyası oluşturuldu: $ENV"
fi

YENI="$KOK.yeni"
rm -rf "$YENI"
cp -r uygulama "$YENI"
case "$TEK" in
  fastapi|flask|django)
    command -v python3 >/dev/null || { echo "python3 gerekli: apt install python3 python3-venv"; exit 1; }
    ;;
  express)
    command -v node >/dev/null || { echo "Node.js 22 veya üstü gerekli: https://nodejs.org"; exit 1; }
    (cd "$YENI" && npm ci --omit=dev --no-audit --no-fund)
    ;;
  razor|blazor) chmod +x "$YENI/@@DLL@@" ;;
esac

# Eski sürüm $KOK.eski olarak kalır; sorun çıkarsa geri dönülebilir.
systemctl stop "$AD" 2>/dev/null || true
if [ -d "$KOK" ]; then rm -rf "$KOK.eski"; mv "$KOK" "$KOK.eski"; fi
mv "$YENI" "$KOK"

case "$TEK" in
  fastapi|flask|django)
    python3 -m venv "$KOK/.venv"
    "$KOK/.venv/bin/python" -m pip install --quiet --disable-pip-version-check -r "$KOK/requirements.txt" -c "$KOK/requirements.lock.txt"
    CALISTIR="$KOK/.venv/bin/python @@ARG@@"
    ;;
  express) CALISTIR="$(command -v node) $KOK/sunucu.js" ;;
  razor|blazor) CALISTIR="$KOK/@@DLL@@" ;;
esac
if [ "$TEK" = django ]; then
  (cd "$KOK"; set -a; . "$ENV"; set +a; export VERI_KLASORU="$VERI"
   .venv/bin/python manage.py migrate --no-input
   .venv/bin/python manage.py collectstatic --no-input >/dev/null)
  chown -R "$AD:$AD" "$VERI"
fi

cat > "/etc/systemd/system/$AD.service" <<SERVIS
[Unit]
Description=$AD web sitesi
After=network.target

[Service]
User=$AD
WorkingDirectory=$KOK
EnvironmentFile=$ENV
Environment=VERI_KLASORU=$VERI HOST=127.0.0.1 PORT=@@PORT@@ ASPNETCORE_URLS=http://127.0.0.1:@@PORT@@ NODE_ENV=production PYTHONUNBUFFERED=1
ExecStart=$CALISTIR
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=$VERI

[Install]
WantedBy=multi-user.target
SERVIS
systemctl daemon-reload
systemctl enable --now "$AD"
sleep 3
if curl -fsS "http://127.0.0.1:@@PORT@@/saglik" >/dev/null; then
  echo "Çalışıyor: http://127.0.0.1:@@PORT@@ (yalnızca bu sunucudan). Dışarı açmak için YAYINLAMA.md içindeki Caddy adımı."
else
  echo "Site yanıt vermedi. Günlük: journalctl -u $AD -n 50"; exit 1
fi
