# Geriye doğru izleme

Örnek: rapor yanlış klasöre yazılıyor.

1. Belirti: `rapor.pdf` proje kökünde.
2. Doğrudan neden: `open(klasor / "rapor.pdf")`, `klasor` boş.
3. Kim verdi: `rapor_yaz(ayar.cikti)`.
4. Ona kim verdi: `Ayar()` dosya okunmadan önce oluşturulmuş.
5. Kök neden: ayar içe aktarma sırasında okunuyor. Düzeltme burada; `rapor_yaz` içine "boşsa şunu kullan" eklemek belirtiyi gizler.

Elle izlenemiyorsa sorunlu işlemin hemen önüne geçici olarak:

```python
import sys, traceback
print("IZ", repr(klasor), file=sys.stderr); traceback.print_stack(limit=8)
```

## Düzelttikten sonra

Aynı hatalı değerin geçtiği yerlere denetim koy: girişte (boş yol reddedilir), işlemde (klasör var mı), tehlikeli yerde (silmeden önce kök denetimi). Yalnızca gerçekten yeni yakalayacağı bir şey varsa.

## Bazen geçen, bazen kalan test

- Sabit bekleme yerine koşulu bekle:
```python
def bekle(kosul, sure=5):
    son = time.monotonic() + sure
    while not kosul():
        if time.monotonic() > son: raise TimeoutError("koşul gerçekleşmedi")
        time.sleep(0.05)
```
- Tek başına geçip toplu kalan test başka testin bıraktığını kullanıyordur. Testleri ikiye bölerek hangisi olduğunu bul.
- Saat, dil, dosya sırası ve rastgelelik testte sabitlenir. Türkçe Windows'ta büyük/küçük harf, ondalık virgül ve cp1254 kodlaması sık nedendir.
