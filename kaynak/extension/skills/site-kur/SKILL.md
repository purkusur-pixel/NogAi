---
name: site-kur
description: "Kullanıcı bir web sitesi, web uygulaması, panel, API veya proje tarif edip 'kur, yap, çalıştır, ayağa kaldır' dediğinde aç. Tarifi çalışan projeye çevirir: arayüz, arka yüz, veritabanı ve yönetim panelini kurar, port seçip açar, dener. Blazor, Razor, Django, FastAPI, Flask, Express, statik; ayrıca Laravel, Next.js, Vue, Go gibi diğerleri. Var olan projeyi çalıştırma, sunucu veya masaüstü paketi yapma, pip, npm ve NuGet güvenlik açıklarını bulup güncelleme de buradadır."
---

# Site kur

## Yeni site

Amaç: kullanıcı tarif eder, çalışan proje aynı turda açılır. Eksik ayrıntıyı makul biçimde kendin tamamla ve seçtiğini sonunda bir cümleyle söyle. Yalnızca tariften ne yapılacağı hiç anlaşılmıyorsa sor.

1. Teknoloji söylendiyse onu kullan, söylenmediyse aşağıdaki tablodan seç. Port söylendiyse onu ver, söylenmediyse `port` alanını boş bırak.
2. `site_ortam` ile gereken araç kurulu mu bak. Eksikse kurulum komutunu göster; `komut_calistir` ile kurulum kullanıcının onayıyla yapılır.
3. `site_kur`. Site kayıt tutacaksa (ürün, haber, randevu gibi) `varliklar` ile çağır. Kullanıcının söylediği port doluysa hatadaki öneriyi sor, kendiliğinden başka porta geçme.
4. `site_calistir` (`varliklar` verildiyse site zaten açıktır), sonra tarif edilen bütün sayfaları yaz (`dosya_oku`, `dosya_duzenle`, `dosya_yaz`). Hazır ana sayfayı olduğu gibi bırakma. Site açıkken değişiklikler kendiliğinden yüklenir; Razor ve Blazor'da birkaç saniye sürebilir.
5. Her sayfayı `site_onizle` ile denetle; hata varsa düzeltip yeniden denetle. Form ve düğme gibi etkileşimleri `webapp-testing` skill'i varsa `site_dene` ile dene. Bitince `tarayicida_ac=true` ile aç, adresi ve varsa panel adresini söyle.

| İhtiyaç | Öneri |
|---|---|
| Tanıtım sitesi, az sayfa, veri yok | statik |
| Kayıt tutan site, yönetim ekranı, veritabanı | django (`varliklar` ile) |
| API ağırlıklı, yapay zekâ veya Python kodu bağlama | fastapi |
| Küçük Python sitesi | flask |
| C# bilen ekip, kurumsal Windows ortamı | razor |
| C# ile canlı, etkileşimli ekranlar | blazor |
| JavaScript bilen ekip | express |

## Başka dil veya çatı

Laravel, Next.js, Vue, Go, Spring Boot, Ruby, Rust gibi her şey aynı yolla açılır. Küçük projede dosyaları kendin yaz; büyük çatıda resmi kurulum komutunu kullan. Sonra tek çağrı: `site_tanit(klasor, ad, baslat, hazirla=[...], calistir=true)`. `hazirla` komutları sırayla proje klasöründe çalışır, `baslat` içinde `{host}` ve `{port}` bulunur. Komutlar soru sormayacak biçimde yazılmalı.

| Çatı | hazirla | baslat |
|---|---|---|
| Next.js | `npx --yes create-next-app@latest . --yes` | `npx next dev -H {host} -p {port}` |
| Vue, React (Vite) | `npm create vite@latest . -- --template vue --no-interactive`, `npm install` | `npx vite --host {host} --port {port}` |
| Laravel | `composer create-project laravel/laravel . --no-interaction` | `php artisan serve --host={host} --port={port}` |
| Düz PHP | | `php -S {host}:{port} -t public` |
| Go | `go mod tidy` | `go run . -adres {host}:{port}` (kodda bu seçeneği oku) |
| Spring Boot | `mvn -q -DskipTests package` | `mvn spring-boot:run -Dspring-boot.run.arguments="--server.address={host} --server.port={port}"` |

Kullanıcının var olan projesi için de `site_tanit` kullan. Hata gelirse günlüğü oku, kodu düzelt, aynı çağrıyı yinele. Veritabanı gerekiyorsa kurulum istemeyen SQLite ile başla.

## Veritabanlı site

`varliklar` blazor, django ve fastapi ile çalışır. Tek çağrıda veritabanı, giriş, yönetim paneli (`/panel`), açık listeler (`/urunler`, `/urunler/1`) ve JSON adresleri (`/api/urunler`) kurulur, site açılıp denenir.

1. Tariften tabloları ve alanları kendin çıkar; sormadan kur, sonunda hangi tabloları açtığını ve hangilerinin ziyaretçilere açık olduğunu yaz. Ad, telefon, e-posta, sipariş gibi kişisel bilgi içeren tabloda `herkese_acik` kullanma.
2. Türler: metin (200 karaktere kadar), uzun_metin, sayi, ondalik (iki basamak, fiyat için), evet_hayir, tarih, secim (`secenekler` ile), iliski (`iliski`: bağlanan tablonun tekil adı).
   `{"ad": "Ürün", "cogul": "Ürünler", "herkese_acik": true, "alanlar": [{"ad": "Ad", "tur": "metin", "zorunlu": true}, {"ad": "Kategori", "tur": "iliski", "iliski": "Kategori"}]}`
3. Bitince panel adresini söyle. Yönetici parolası `veri/yonetici-parolasi.txt` dosyasındadır; dosyayı okuma, yerini söyle.
4. Ana sayfayı ve açık listelerin görünümünü siteye göre yaz. Örnek kayıt ekleme; kullanıcı panelden ekler.

Sonradan:
- Yeni tablo: `site_varlik_ekle`.
- Var olan tabloda alan ekleme, silme, değiştirme: model dosyasını düzenle (fastapi `app/modeller.py`, django `sayfalar/models.py`, blazor `Tablolar/Modeller.cs`), hemen ardından `site_veritabani_guncelle`. Panel ve API yeni alanı kendiliğinden gösterir. Dolu tabloya eklenen alan boş bırakılabilir olmalı. Alan silmek içindeki veriyi siler; önce kullanıcıya sor.
- Alanın yanındaki `info`, `PANEL`, `__panel__`, `Display` ve `Varlik` bilgilerini koru; panel bunlardan okunur.

Panelde tek yönetici vardır. Ziyaretçi üyeliği, ödeme veya dosya yükleme ayrıca yazılır.

## Kod yazarken

- Başlık ve açıklama `site.json` içindedir. Biçim `stil.css` içindedir; hazır görünüm yalnızca başlangıçtır, renk, yazı ve yerleşimi siteye göre değiştir. Örnek metin, uydurma yorum, sahte sayı veya logo koyma; bilmediğin bilgiyi sor.
- Parola, API anahtarı, bağlantı dizesi koda yazılmaz. Adını `.env.example` dosyasına ekle, kodda ortam değişkeninden oku, değeri `.env` dosyasına kullanıcının kendisinin yazmasını iste. `.env` dosyasını okuma, değeri sohbette isteme.
- Kullanıcının girdiği metni SQL'e parametreyle geçir, sayfada şablonun kaçış işleviyle göster.
- Form: Django (`{% csrf_token %}`), Razor (`<form method="post">`) ve Blazor (`<EditForm>` veya `<AntiforgeryToken />`) korumayı kendisi yapar. FastAPI'de `varliklar` ile kurulan projede `panel.csrf_denetle` hazırdır. Flask için `flask-wtf`, diğerlerinde form eklenince CSRF koruması ekle.
- Kalıcı veri (veritabanı, yüklenen dosya) `VERI_KLASORU` içine yazılır. Güncellemede yalnızca orası korunur.
- `/saglik` adresini silme; kurulum betikleri sitenin açıldığını buradan anlar.
- `varliklar` ile kurulmamış Django projesinde model değişince `makemigrations` ve `migrate` komutlarını `.venv` içindeki Python ile çalıştır. Yönetici hesabını (`createsuperuser`) kullanıcı kendi terminalinde açar.

## Erişim

Site yalnızca bu bilgisayardan açılır. Kullanıcı telefonundan veya başka bilgisayardan bakmak isterse `site_aga_ac`; işi bitince `site_calistir` yeniden yerele döndürür.

## Yayınlama

`site_paketle` hedefleri: `linux`, `windows`, `docker`, `masaustu`. Yalnızca zip üretir, hiçbir yere göndermez. Adımları kullanıcıya kısa anlat; tamamı paketteki YAYINLAMA.md içindedir. Yayından önce `paket_tara` çalıştır.

Gerçek sunucuya yükleme (scp, ssh, FTP, bulut komutu) ayrı bir karardır: hedef sunucuyu ve ne olacağını yaz, kullanıcının açık onayını bekle, sonra `komut_calistir` ile tek adımda bir komut çalıştır. Sunucu parolasını sohbette isteme.

Masaüstü paketi yalnızca üzerinde çalışılan işletim sistemi içindir.

## Paket güvenliği

1. `paket_tara`. Sonucu önem sırasıyla özetle: paket, kurulu sürüm, açık, önerilen sürüm. "Denetlenemedi" olanları temiz diye anlatma.
2. Kullanıcı hangilerini istediğini söylemeden `paket_guncelle` çağırma. BÜYÜK SÜRÜM olanları ayrı sor: kodda değişiklik gerekebilir. Aynı ana sürümde kalan seçenek varsa onu da söyle.
3. Büyük sürümleri diğerlerinden ayrı çağrıda güncelle; sorun çıkarsa hangisinden olduğu belli olur.
4. Güncelleme öncesinde yedek alınır, site açılmazsa kendiliğinden geri dönülür. Ardından önemli sayfaları `site_onizle` ile denetle ve yeniden `paket_tara` çalıştır.
5. "Geri al" denirse `paket_geri_al`.

Yeni paket gerekiyorsa `paket_ekle` kullan; adı ve bilinen açıkları denetler. Paket adlarını tahmin etme.

Denetimde paket adları ve sürümleri PyPI, npm, NuGet ve OSV kayıtlarına sorulur; kod gönderilmez.
