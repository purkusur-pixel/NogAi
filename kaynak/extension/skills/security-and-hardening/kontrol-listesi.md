# Yayın öncesi kontrol

**Giriş ve yetki**
- [ ] Korunan her adreste oturum ve kayıt sahipliği denetleniyor
- [ ] Parola özeti argon2, scrypt veya bcrypt; sıfırlama bağlantısı tek kullanımlık ve süreli
- [ ] Girişte hız sınırı var (15 dakikada yaklaşık 10 deneme); birden çok sunucu varsa sayaç ortak
- [ ] Vekil sunucu arkasında gerçek istemci IP'si doğru okunuyor
- [ ] Oturum çerezi HttpOnly, Secure, SameSite; çıkışta oturum sunucuda da siliniyor

**Girdi ve çıktı**
- [ ] Her giriş şemayla denetleniyor, fazladan alanlar atılıyor
- [ ] SQL parametreli, HTML kaçışlı, CSRF koruması açık
- [ ] Yüklemede boyut sınırı, izinli tür, içerik denetimi; dosya adı yeniden üretiliyor ve web kökü dışında
- [ ] Yanıtta parola özeti, sıfırlama anahtarı gibi alanlar yok
- [ ] Hata sayfası iç ayrıntı göstermiyor; hata ayıklama kapalı

**Başlıklar ve ağ**
- [ ] HTTPS, HSTS, `X-Content-Type-Options: nosniff`, `frame-ancestors`, CSP `default-src 'self'` ile başlıyor
- [ ] CORS açık listeyle; `*` ile kimlik bilgisi birlikte kullanılmıyor

**Anahtar ve paket**
- [ ] Kodda ve git geçmişinde anahtar yok; `.env` git dışında, `.env.example` var
- [ ] Kilit dosyası depoda; ulaşılabilir kritik ve yüksek açık kalmadı
- [ ] Yeni paketin adı, sahibi ve yaşı denetlendi (benzer adlı sahte paket)
- [ ] Ertelenen her açık için neden ve tarih yazıldı

**Veri ve yapay zekâ**
- [ ] Kişisel veri amacıyla sınırlı, saklama süresi var, dışa aktarma ve silme çalışıyor
- [ ] Yedek alınıyor ve geri yükleme denendi
- [ ] Model araçları en az yetkiyle; yıkıcı işlem onay istiyor; harcama sınırı var
- [ ] Bir kullanıcının belgesi başkasının aramasına çıkmıyor
