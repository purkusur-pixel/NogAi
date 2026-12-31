---
name: belge-sablonlari
description: "Raporu (kılavuz, literatür taraması, değerlendirme, kısa özet) Word, ders ve proje sunusunu PowerPoint olarak kullanıcının önceki belgelerinin görünümüyle hızlıca üretir. Rapor veya sunu istendiğinde ilk tercih; dergi makalesi için word-belgesi."
---

# Belge şablonları

Yazı tipi, renk, tablo ve yerleşim hazırdır. Sen yalnızca içeriği yaz; biçim için Python kodu yazma.

## Rapor: `rapor_uret`

| Şablon | Ne zaman |
|---|---|
| `kilavuz` | Konu anlatımı, ders notu, uzun kılavuz, makine öğrenmesi çalışmasının anlatımı. Kapak, içindekiler, her bölüm yeni sayfada |
| `literatur` | Literatür taraması, dönem projesi raporu. Ortalı kapak, renkli başlıklar, çalışma künyeleri |
| `degerlendirme` | Sürüm, ürün veya kalite değerlendirmesi. Kapaksız, sık maddeli |
| `ozet` | 2-3 sayfalık deney veya karşılaştırma özeti |

1. Bölüm düzenini bilmiyorsan önce `rapor_iskeleti` çağır, köşeli parantezleri doldur. Dolduramadığın satırı sil; `[...]` bırakma. Yalnızca ad, numara gibi kullanıcının bileceği bilgiler köşeli parantezle kalabilir ve yanıtta söylenir.
2. Kısa raporda metni `icerik` alanına yaz. Uzun raporda her bölümü ayrı `.md` dosyası olarak kaydet, sonra hepsini `dosyalar` ile sırayla ver.
3. Bölüm `#`, alt başlık `##`, onun altı `###`. Kapaktaki başlığı içerikte tekrarlama.

Markdown'a ek yazımlar:

- `> Dikkat: ...` gri kutu. `Uygulama:`, `Kendini test et:` de olur; her etiket kutuda yeni satır başlatır.
- Başlık satırı boş iki sütunlu tablo (`| | |`) çalışma künyesi olur.
- Hücrenin başına `{!}` yazılırsa hücre turuncu olur. `{!yesil}`, `{!kirmizi}`, `{!sari}`, `{!mavi}` de var.
- `$$ ŷ = β₀ + β₁x₁ $$` ortalı formül. LaTeX komutu değil, Unicode yaz.
- `![Şekil 1.1 — açıklama](dosya.png)` görsel ve alt yazısı.
- `[@kimlik]` atıf; kimlik `kaynakca_ekle` sonucundan gelir, kaynakçayı araç yazar.

Grafik (`tur`: sutun, cubuk, cizgi, dagilim, histogram). `notlar` okla gösterilen açıklama kutularıdır:

```grafik
{"tur": "cizgi", "baslik": "Başlık", "x": [1, 2, 3], "seriler": [{"ad": "eğitim", "degerler": [0.7, 0.9, 1.0]}, {"ad": "test", "degerler": [0.7, 0.85, 0.8]}], "x_ad": "derinlik", "y_ad": "doğruluk", "notlar": [{"x": 3, "y": 0.8, "metin": "Test düşüyor: ezber"}], "yazi": "Şekil 1.2 — ..."}
```

Akış şeması:

```akis
{"baslik": "Başlık", "adimlar": [{"baslik": "1. Veri", "metin": "kısa açıklama"}, {"baslik": "2. Eğit", "metin": "kısa açıklama"}], "yazi": "Şekil 1.3 — ..."}
```

## Sunu: `sunum_uret`

`proje`: ders ve araştırma projesi, mavi vurgu. `olay`: olay ve sorun incelemesi, kırmızı vurgu, altta kaynak ve sayfa numarası.

Her slayt `etiket` (bölüm adı), `baslik` ve `bloklar` alır. Başlık, slaytın söylediği tek fikirdir. Bir slaytta 1-3 blok yeter. Aynı bloğu art arda slaytlarda kullanma.

| Blok `tur` | Alanlar |
|---|---|
| `kartlar` | `ogeler`: `baslik`, `metin`, `maddeler`, `etiket`, `vurgu` |
| `sayilar` | `ogeler`: `deger` (büyük sayı), `metin` |
| `adimlar` | `ogeler`: `baslik`, `metin`; en çok 6. `yon: "dikey"` mimari şema için |
| `zaman` | `ogeler`: `deger` (tarih), `metin` |
| `maddeler` | `maddeler`; `sutun: 2` iki sütun |
| `tablo` | `basliklar`, `satirlar`, `vurgu_satir` (1'den başlar) |
| `grafik` | `grafik` (sutun, cubuk, cizgi, halka, pasta), `etiketler`, `degerler` veya `seriler`, `birim`, `vurgu` (öne çıkan etiket) |
| `gorsel` | `dosya`, `metin` |
| `serit` | `ogeler`: `baslik`, `metin`, `oran` (eğitim, doğrulama, test bölünmesi gibi) |
| `cipler` | `ogeler`: kısa adlar; seçili olan `{"baslik": "...", "vurgu": true}` |
| `kod` | `kod`, `etiket`, `dipnot` |
| `yan_yana` | `sol`, `sag`: blok listeleri; `oran` 0.25-0.75 |
| `sonuc` | `metin`: slaytın altındaki çıkarım cümlesi |
| `metin`, `dipnot` | `metin` |
| `kaynaklar` | `ogeler` |

`vurgu`: `true` ana renk, `"ikinci"` karşı renk, `"dolu"` renkli zemin. Tek cümlelik renkli slayt için `duzen: "bolum"`, son slayt için `duzen: "kapanis"` yaz; bunlar blok istemez.

"İçerik sığmıyor" hatasında metni kısalt veya slaytı ikiye böl, sonra yeniden çağır.

## Doğruluk

Kaynağı olmayan sayı, tarih veya yazar adı yazma. Sonuç sayıları kullanıcının dosyasından ya da çalıştırılan koddan gelmeli.
