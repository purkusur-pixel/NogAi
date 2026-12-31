# @@AD@@: Linux sunucuya kurulum

Ubuntu 24.04, Debian 13 veya systemd kullanan benzer bir sunucu içindir (64 bit Intel/AMD).

1. Zip dosyasını sunucuya kopyalayın: `scp @@AD@@-linux.zip kullanici@sunucu:`
2. Sunucuda: `unzip @@AD@@-linux.zip && cd @@AD@@ && sudo ./kur.sh`
   - Python sitelerinde önce: `sudo apt install python3-venv unzip curl`. Express için Node.js 22 veya üstü. ASP.NET ve statik sitede ek program gerekmez.
3. Alan adı şu an `@@ALAN@@`. Farklıysa `/etc/@@AD@@.env` içindeki IZINLI_ADRESLER satırını ve Caddyfile dosyasını düzeltin.

## İnternete açmak

1. Alan adınızın DNS A kaydını sunucunun IP adresine yönlendirin.
2. Sunucuda yalnızca 80 ve 443 portlarını açın. @@PORT@@ portunu dışarı açmayın.
3. Caddy kurun (`sudo apt install caddy` veya https://caddyserver.com/docs/install), paketteki Caddyfile içeriğini `/etc/caddy/Caddyfile` dosyasına koyun, `sudo systemctl reload caddy` çalıştırın. HTTPS sertifikası kendiliğinden alınır.

## Güncelleme ve bakım

- Yeni paketle `sudo ./kur.sh` yeniden çalıştırılır. Ayarlar (`/etc/@@AD@@.env`) ve veriler (`/var/lib/@@AD@@`) korunur, önceki sürüm `/opt/@@AD@@.eski` olarak kalır.
- Günlük: `journalctl -u @@AD@@ -f`
- `/var/lib/@@AD@@` klasörünü düzenli yedekleyin.
