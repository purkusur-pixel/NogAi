#!/usr/bin/env bash
set -euo pipefail
# nogai.com.tr — Oracle Linux 9.8 (aarch64) Tek Komut Kurulum Betiği
# Kullanım: sudo bash kurulum.sh [--email eposta@ornek.com]

DOMAIN="nogai.com.tr"
PORT="8170"
EMAIL=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --email) EMAIL="${2:-}"; shift 2 ;;
    --port) PORT="${2:-8170}"; shift 2 ;;
    *) shift ;;
  esac
done

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "==> 1/4 Konteyner derleniyor ve başlatılıyor (127.0.0.1:${PORT})..."
NOGAI_PORT="$PORT" docker compose up -d --build

echo "==> 2/4 Konteyner sağlık denetimi..."
for i in $(seq 1 15); do
  if curl -sf "http://127.0.0.1:${PORT}/saglik" >/dev/null; then
    echo "  [tamam] http://127.0.0.1:${PORT}/saglik yanıt verdi."
    break
  fi
  sleep 1
done

mkdir -p /var/www/letsencrypt
CONF="/etc/nginx/conf.d/${DOMAIN}.conf"
CERT="/etc/letsencrypt/live/${DOMAIN}/fullchain.pem"

# Önce HTTP-only conf ile Certbot webroot doğrulaması yap (sertifika yoksa)
if [[ ! -f "$CERT" ]]; then
  echo "==> 3/4 Geçici HTTP Nginx ayarı yazılıyor ve Let's Encrypt sertifikası isteniyor..."
  cat > "$CONF" <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAIN} www.${DOMAIN};
    location /.well-known/acme-challenge/ { root /var/www/letsencrypt; }
    location / {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    location /ws {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }
}
EOF
  nginx -t && systemctl reload nginx
  CERT_EMAIL_ARG="--register-unsafely-without-email"
  [[ -n "$EMAIL" ]] && CERT_EMAIL_ARG="--email ${EMAIL}"
  if /usr/local/bin/certbot certonly --webroot -w /var/www/letsencrypt -d "$DOMAIN" -d "www.${DOMAIN}" --non-interactive --agree-tos $CERT_EMAIL_ARG; then
    echo "  [tamam] SSL sertifikası alındı."
  else
    echo "  [uyarı] Certbot sertifika alamadı (DNS henüz 88.96.47.63 adresine yönlenmemiş olabilir)."
    echo "  DNS yönlenince şu komutu çalıştırın: sudo bash $DIR/kurulum.sh"
    exit 0
  fi
fi

echo "==> 4/4 HTTPS + HTTP/2 + WSS (/ws) Nginx ayarı yazılıyor..."
cat > "$CONF" <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAIN} www.${DOMAIN};
    location /.well-known/acme-challenge/ { root /var/www/letsencrypt; }
    location / { return 301 https://${DOMAIN}\$request_uri; }
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name ${DOMAIN} www.${DOMAIN};

    ssl_certificate     /etc/letsencrypt/live/${DOMAIN}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${DOMAIN}/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer" always;

    location /ws {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }

    location / {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

nginx -t && systemctl reload nginx
echo ""
echo "TAMAM! https://${DOMAIN} ve https://${DOMAIN}/mobil (PWA) yayında."
