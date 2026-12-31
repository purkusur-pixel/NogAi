# @@AD@@: Windows sunucuya kurulum

Windows Server 2019 veya üstü, ya da Windows 10/11 içindir (64 bit).

1. Zip dosyasını sunucuya kopyalayıp açın.
2. Yönetici olarak açılan PowerShell ile klasöre girip çalıştırın: `powershell -ExecutionPolicy Bypass -File .\kur.ps1`
   - Python sitelerinde önce Python'u bütün kullanıcılar için kurun. Express için Node.js 22 veya üstü. ASP.NET ve statik sitede ek program gerekmez.
3. Alan adı şu an `@@ALAN@@`. Farklıysa `C:\Siteler\@@AD@@\ayarlar.env` içindeki IZINLI_ADRESLER satırını ve Caddyfile dosyasını düzeltin.

Site, bilgisayar açılınca kendiliğinden başlayan "Site-@@AD@@" zamanlanmış göreviyle, düşük yetkili Yerel Hizmet hesabında çalışır.

## İnternete açmak

1. Alan adınızın DNS A kaydını sunucunun IP adresine yönlendirin.
2. Sunucuda yalnızca 80 ve 443 portlarını açın. @@PORT@@ portunu dışarı açmayın.
3. Caddy'yi https://caddyserver.com/download adresinden indirip `C:\Caddy` klasörüne koyun, paketteki Caddyfile dosyasını yanına kopyalayın, `caddy run` ile deneyin. Hizmet olarak kurmak için: https://caddyserver.com/docs/running#windows-service. HTTPS sertifikası kendiliğinden alınır.
   IIS kullanıyorsanız Caddy yerine URL Rewrite ve ARR eklentileriyle `http://127.0.0.1:@@PORT@@` adresine yönlendirebilirsiniz.

## Güncelleme ve bakım

- Yeni paketle `kur.ps1` yeniden çalıştırılır. `ayarlar.env` ve `veri` korunur, önceki sürüm `eski` klasöründe kalır.
- Günlük: `C:\Siteler\@@AD@@\veri\site.log`
- `veri` klasörünü düzenli yedekleyin.
