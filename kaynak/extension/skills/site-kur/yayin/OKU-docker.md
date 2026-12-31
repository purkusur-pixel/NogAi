# @@AD@@: Docker ile kurulum

1. Zip dosyasını Docker kurulu makineye kopyalayıp açın.
2. Pakette `env.ornek` varsa `.env` adıyla kopyalayın ve GIZLI_ANAHTAR değerini doldurun (`openssl rand -hex 32`).
3. Denemek için `docker compose up -d --build`. Site http://127.0.0.1:@@PORT@@ adresinde yalnızca o makineden açılır. (Statik sitede bu adım doğrudan yayına alır.)

## İnternete açmak

1. Alan adınızın DNS A kaydını sunucunun IP adresine yönlendirin.
2. Sunucuda yalnızca 80 ve 443 portlarını açın. @@PORT@@ portunu dışarı açmayın.
3. Alan adı `@@ALAN@@` değilse Caddyfile ve `.env` içinde düzeltin.
4. `docker compose --profile yayin up -d --build`. HTTPS sertifikası kendiliğinden alınır.

Veriler `veri` adlı Docker biriminde kalır; düzenli yedekleyin.
