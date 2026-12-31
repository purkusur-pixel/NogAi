---
name: svg-cizici
description: "Şema, akış şeması, araştırma modeli, PRISMA, zaman çizelgesi, iş takvimi, zihin haritası, simge, logo, afiş, bilgi grafiği çizer; Python kodunu açıklamalı akış şemasına çevirir. Çizimi Python yapar, PNG verir; sohbetle veya elle düzelttirir; TIFF, PDF yapar."
---

# Şema ve çizim

Varsayılan yol Python'dur: kısa tanımı yaz, `sema_ciz` veya `kod_semasi` çizsin. Yanıta veya dosyaya elle uzun SVG yazma. Kullanıcıya PNG'yi göster; `.svg` düzeltme kaynağıdır, sorulmadıkça anlatma.

## Hangi araç

| İş | Araç |
|---|---|
| Aşağıdaki şema türlerinden biri | `sema_ciz`. Yalnızca kısa tanımı yaz, koordinat veya SVG yazma |
| Var olan Python kodunun akışı | `kod_semasi`. Kodu okuyup tanımı kendin çıkarma |
| Afiş, desen, geometri, süs | `python-araclari` skill'i açıksa `arac_ara`; `canvas-design` açıksa `afis_ciz`, `desen_uret` |
| Kullanıcı açıkça SVG istedi ya da hazır türlere uymayan simge, logo, illüstrasyon, deney düzeneği | `cizim_olustur` (çok kredi harcar). Çok basitse SVG'yi kendin yazıp `cizim_kaydet` |
| Var olan çizimde küçük değişiklik | `cizim_incele`, sonra `cizim_duzelt`. Dosyayı okuyup baştan yazma |
| Şemaya adım ekleme, çıkarma, stil veya yön değiştirme | `sema_ciz` ile `guncelle: dosya.svg` ve değişen alanlar |
| Kullanıcı elle düzeltmek isterse | `cizim_duzenleyici` |
| Beğenilmeyen değişiklik | `cizim_geri_al` |
| Makale veya baskı için dosya | `cizim_aktar` |

Kullanıcı stil söylemezse: makale, tez, dergi için `akademik` (gri tonlu, baskıya uygun); sunu ve web için `renkli`; koyu zemin için `koyu`.
Sayı, katsayı, anlamlılık düzeyi ve kaynak uydurma. Kullanıcı vermediyse yazma veya sor.
Araç `Uyarı:` döndürürse düzelt ya da kullanıcıya söyle. PRISMA'da sayılar tutmuyorsa hangi sayının yanlış olduğunu kullanıcıya sor, kendin değiştirme.
Veriden grafik (sütun, saçılım vb.) bu skill'in işi değildir; veri analizi skill'ini kullan (Matplotlib ile çizer).

## `sema_ciz` tanımları

**akis** (Mermaid flowchart): `A([Başla]) --> B{Uygun mu?}`, `B -->|Evet| C[Devam]`, `B -.-> D[/Veri/]`, `E[(Veritabanı)]`, `F((Daire))`, `G{{Hazırlık}}`. Grup: `subgraph Ad` … `end`. Renk: `C:::mavi`. Renkler: beyaz gri mavi yesil sari kirmizi mor turkuaz turuncu vurgu koyu soluk.
Kutuya kod: açıklamadan sonra ` | ` ve kod, ör. `C[Ödemeyi al | sonuc = odeme_al(siparis)]`, `B{Stok var mı? | stok[urun] > 0}`. Satır başı `<br>`. Kod kısa olsun (1-3 satır), kullanıcının kodunda ne varsa onu yaz. Python dışındaki dillerde kod akışını böyle çiz.

**model** (araştırma modeli; soldan sağa, düz ok): `X[Bağımsız] -->|H1: β = 0,42| Y[Bağımlı]`. Gizil değişken `((...))`. Korelasyon `A <-->|r = 0,30| B`. Moderatör: `moderatör: Z[Cinsiyet] -> X-Y : H3` (önce X --> Y yolu yazılmalı).

**prisma**: her satır `alan: sayı`. Alanlar: `veritabani` (`Scopus = 540; TR Dizin = 90` olabilir), `kayit_sistemi`, `yinelenen`, `otomasyon`, `diger_cikarilan`, `taranan`, `tarama_dislanan`, `aranan`, `erisilemeyen`, `degerlendirilen`, `dislanan` (`Dil = 12; Tam metin yok = 5`), `dahil_calisma`, `dahil_yayin`. İngilizce için `dil: en`.

**agac**, **zihin**: girintili liste, ilk satır kök.
**zaman**: `2019: olay`. **gantt**: `İş adı: 1-3, 6`; iki noktasız satır bölüm başlığıdır; `birim: Hafta`.
**dongu**: `Adım: açıklama`; ortadaki yazı `merkez: ...`. **venn**: `A: Ad | özellik; özellik`, `B: ...`, `AB: ortak` (C, AC, BC, ABC).
**matris** (SWOT): `Güçlü yönler: madde; madde`. **katman**: `Katman: parça; parça`. **piramit**: üstten alta `Basamak: açıklama`.
**sira** (Mermaid sequenceDiagram): `A->>B: istek`, `B-->>A: yanıt`, `Note over A,B: not`.

## `cizim_duzelt` işlemleri

`[{"islem": "metin", "id": "d-B", "metin": "Yeni yazı"}, {"islem": "renk", "id": ["d-A", "d-C"], "dolgu": "mavi"}]`

| islem | alanlar |
|---|---|
| metin | id, metin (kutu gerekirse büyür) |
| renk | id, dolgu, cizgi, yazi: renk adı, `#2a65ad` veya `yok` |
| tasi | id, dx, dy veya x, y (bağlantılar izler) |
| olcekle | id, oran |
| sil, one, arkaya | id |
| nitelik | id, ad, deger (ör. stroke-width, 3) |
| ekle | svg (öğe kodu), icine (isteğe bağlı grup kimliği) |
| resim | dosya (fotoğrafın yolu), genislik, x, y. Araç "atıf zorunlu" derse kaynak satırını çizime yazı olarak ekle veya kullanıcıya ver |

## Aktarma

Dergiler çoğunlukla 300 dpi (fotoğraf), 600 dpi ve üzeri (çizgi şekil) ile TIFF veya PDF ister; kullanıcı derginin kuralını söylediyse onu uygula. Tek sütun yaklaşık 85 mm, çift sütun 175 mm. PDF çoğu şemada vektördür; araç görüntüye düştüyse bunu söyler. `.svg` dosyası Word, PowerPoint, PDF ve slayt skill'lerinde görsel olarak kullanılabilir.
