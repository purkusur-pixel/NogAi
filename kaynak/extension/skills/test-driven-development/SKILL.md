---
name: test-driven-development
description: "Yeni özellik veya hata düzeltmesinde önce başarısız testi, sonra kodu yazdırır. Testli çalışan projelerde veya kullanıcı test istediğinde kullan."
---

# Önce test

Testin başarısız olduğunu görmediysen neyi sınadığını bilmiyorsun.

Tek kullanımlık deneme, ayar dosyası ve yalnızca görünüm değişikliğinde gerekmez. Projede test düzeni yoksa kurmadan önce sor; küçük Python projesinde `pytest` yeter.

## Döngü

**1. Kırmızı.** Tek davranışı anlatan en küçük testi yaz. Adı davranışı söylesin.

```python
def test_bos_eposta_reddedilir():
    with pytest.raises(ValueError, match="E-posta gerekli"):
        kaydet(eposta="")
```

**2. Başarısız olduğunu gör.** `python -m pytest test_kayit.py -q`. Doğru nedenle kalmalı: davranış eksik olduğu için; yazım veya içe aktarma hatası yüzünden değil. Hemen geçiyorsa var olanı sınıyorsun, testi düzelt.

**3. Yeşil.** Testi geçiren en yalın kodu yaz. İstenmeyen seçenek ekleme.

**4. Geçtiğini gör.** Önce bu test, sonra projenin bütün testleri. Kod kalırsa kodu düzelt, testi gevşetme. Senin yüzünden olmasa da kalan testi raporda adıyla söyle.

**5. Toparla.** Testler yeşilken tekrarı kaldır, adları düzelt. Davranış ekleme. Sonra yeni davranış için 1'e dön.

Kodu testten önce yazdıysan kendi yeni kodunu geri al ve testten başla. Kullanıcının var olan koduna dokunma: ona önce bugünkü davranışı saptayan test yaz.

## Hata düzeltirken

Önce hatayı üreten test, sonra düzeltme. Test hem düzeltmeyi kanıtlar hem hatanın dönmesini önler.

## Takılırsan

| Durum | Anlamı |
|---|---|
| Nasıl sınanacağı belli değil | Önce olmasını istediğin çağrıyı ve beklentiyi yaz |
| Her şeyi taklit etmek gerekiyor | Parçalar birbirine fazla bağlı; bağımlılığı dışarıdan ver |
| Hazırlık çok uzun | Tasarım karışık; arayüzü sadeleştir |

Testi yazarken veya taklit nesne eklerken `iyi-test.md` oku.

## Bitirmeden

- Her yeni davranışın testi var ve her birinin kaldığını gördün.
- Bütün testler geçiyor, çıktıda uyarı yok.
- Boş, hatalı ve sınır değerler sınandı.
- Raporda çalıştırdığın komut ve sonucu yazıyor.
