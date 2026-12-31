# İyi test

**Neyi yakalayacağını söyle.** Testi yazmadan önce: hangi yanlış değişiklik bunu düşürür? Yanıt yoksa testi yazma.

**Beklenen değeri elle yaz.** Sınanan kodla hesaplanan beklenti hep geçer.
```python
# Yanlış: assert kdvli(100) == 100 * (1 + KDV)
assert kdvli(100) == 120
```

**Davranışı sına, metni değil.** Sabitin değerini, iletinin tam sözcüklerini, iç yapıyı sınama. "Beş kez denenir, altıncı olmaz" bir davranıştır; `DENEME == 5` değildir.

**Kendi kodunu sına.** Çerçevenin veya kütüphanenin işini yeniden sınama.

**Gerçeğini kullan.** Dosya için `tmp_path`, veritabanı için bellek içi SQLite. Yalnızca yavaş veya dış olanı (ağ, ödeme, saat) taklit et.
- Taklit nesnenin çağrıldığını sınamak yetmez; sonucu sına.
- Taklit yanıt gerçeğin bütün alanlarını taşısın.
- Yalnızca testin kullandığı işlevi asıl sınıfa ekleme.

**Son denetim.** Kodu aklından boz: yanlış sabit, ters koşul, unutulmuş kayıt, boş dönüş. Hiçbir test düşmüyorsa orası korunmuyor.

**Kötü işaretler:** adında "ve" geçen test, kasıtlı her değişiklikte kırılan test, hazırlığı testten uzun olan test, yalnızca kapsama oranı için yazılan test.
