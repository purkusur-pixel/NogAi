---
name: webapp-testing
description: "Yazılan sitenin gerçek tarayıcıda çalıştığını dener: düğme ve form adımları, konsol ve ağ hataları, telefon görünümü, kırık bağlantı, ekran görüntüsü."
---

# Site deneme

Kod yazıldıktan sonra "çalışıyor" demeden önce burada dene.

## Sıra

1. Site açık değilse `site-kur` skill'indeki `site_calistir` ile aç. Kullanıcının kendi projesi için önce `site_tanit`. Tek HTML dosyası için sunucu gerekmez, dosya yolunu ver.
2. Önce adımsız `site_dene` çağır. Sayfa açılmıyorsa veya hata varsa önce onu düzelt.
3. Seçicileri koddan oku, tahmin etme. Kullanıcının yapacağı işi adımlara çevir ve her işlemden sonra bir beklenti koy.
4. Başarısız adımı düzelt, aynı adımları yeniden çalıştır. Beklentiyi, geçsin diye gevşetme.
5. Sonucu bildir: ne denendi, ne geçti, ne denenmedi.

## Örnek

```json
{"url": "http://localhost:5000/iletisim", "adimlar": [
  {"eylem": "tikla", "secici": "text=Gönder"},
  {"eylem": "metin_var", "deger": "E-posta gerekli"},
  {"eylem": "doldur", "secici": "#eposta", "deger": "deneme@example.com"},
  {"eylem": "tikla", "secici": "text=Gönder"},
  {"eylem": "metin_var", "deger": "Teşekkürler"}
]}
```

Beklentiler: `gorunur`, `gizli`, `metin_var`, `metin_yok`, `adres` (adresin içinde geçen parça), `sayi` (seçiciye uyan öğe sayısı). Her biri 8 saniyeye kadar bekler; araya `bekle` koymak çoğu zaman gerekmez.

## Neyi denemeli

- Asıl iş: kullanıcının sitede yapacağı ilk şey baştan sona.
- Boş ve hatalı form. Türkçe harfli ve çok uzun metin.
- Giriş gereken sayfa girişsiz açılınca ne oluyor.
- Yayından önce ana sayfada `baglantilar=true`.

## Sınırlar

- Adımlar yalnızca bu bilgisayardaki sitede çalışır. Dış adres yalnızca açılıp bakılır; dışarıda işlem için `tarayici` skill'i vardır.
- Silme ve kayıt adımları sitenin veritabanını gerçekten değiştirir. Gerçek veri varsa önce sor.
- Ekran görüntüsünü göremiyorsan görünüm hakkında yorum yapma; `gorsel_sor` aracıyla sor veya kullanıcıya bırak.
- "GEÇTİ", yalnızca denenen adımlar içindir.
