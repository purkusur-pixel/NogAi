---
name: canvas-design
description: "Afiş, kapak, davetiye, sosyal medya görseli gibi tek sayfalık tasarımı Python ile PDF ve PNG olarak çizer. Fotoğraf üretmez, grafik ve akış şeması için değildir."
---

# Afiş ve kapak tasarla

1. Kesin bilgileri al: başlık, tarih, yer, düzenleyen, logo dosyası, boyut. Eksik olanı sor, uydurma.
2. Tek bir görsel fikir seç: konudan gelen bir biçim (dalga, halka, katman, büyük bir harf). Bir cümleyle yaz.
3. En çok üç renk ve bir zemin, en çok iki yazı tipi. Bir öğe çok büyük, gerisi sakin.
4. `afis_ciz` çağır. "Düzeltilecek" satırları bitene kadar düzelt, en çok 4 kez.
5. Görüntüyü görebiliyorsan bak; göremiyorsan `gorsel_sor` ile "yazı taşması, boş kalan yer, denge" sor. Süs ekleme, var olanı hizala ve sadeleştir.

## Ölçü

Konum ve boyutlar yüzdedir: `x`, `genislik`, `yaricap` sayfa genişliğinin; `y`, `yukseklik`, `boy` sayfa yüksekliğinin yüzdesi. Sol üst köşe 0,0. `y` öğenin üst kenarıdır. İlk öğe en altta kalır.

## Öğeler

| tur | Alanlar |
|---|---|
| metin | x, y, metin, boy, yazi, renk, genislik (satır böler), hiza (sol, orta, sag), satir_araligi, harf_araligi (0.1 gibi), buyuk, aci |
| dikdortgen | x, y, genislik, yukseklik, renk, cizgi (kenar rengi), kalinlik, yuvarlak, aci |
| daire | x, y (merkez), yaricap, renk, cizgi, kalinlik |
| cizgi | x, y, x2, y2, renk, kalinlik |
| cokgen | noktalar [[x,y],...], renk |
| gorsel | dosya, x, y, genislik, yukseklik (oran korunur, taşan kırpılır) |
| desen | x, y, genislik, yukseklik, cesit (nokta, cizgi, halka, dalga, ucgen, isin), adet, renk, kalinlik, tohum |

Hepsinde `saydamlik` (0-1). `genislik` verilmeyen metinde `hiza`, `x` noktasına göredir. `buyuk` Türkçe i ve ı harflerini doğru çevirir.

## Yazı tipleri

- Güçlü başlık: BigShoulders-Bold, Boldonse-Regular, Outfit-Bold, SmoochSans-Medium, Tektur-Medium
- Zarif başlık: Gloock-Regular, YoungSerif-Regular, PoiretOne-Regular, Jura-Light
- Metin: WorkSans-Regular, InstrumentSans-Regular, BricolageGrotesque-Regular, CrimsonPro-Regular, Lora-Regular, LibreBaskerville-Regular
- Teknik: JetBrainsMono-Regular

Çoğunun -Bold, bazılarının -Italic biçimi de var; yanlış adda araç listeyi verir.

## Başlangıç değerleri

A4 afişte başlık boy 7-12, alt başlık 2.5-3.5, bilgi 1.6-2. Kenar boşluğu en az 7. Yazının altına desen gelecekse arasına düz renkli dikdörtgen koy.

```json
{"boyut": "a4", "zemin": "#f7f5ef", "ogeler": [
  {"tur": "desen", "cesit": "dalga", "x": 0, "y": 0, "genislik": 100, "yukseklik": 52, "adet": 34, "renk": "#0a4d8c", "kalinlik": 1.2},
  {"tur": "metin", "x": 8, "y": 58, "genislik": 84, "metin": "Karadeniz'in Sesi", "boy": 8, "yazi": "Gloock-Regular", "renk": "#0d2b45", "satir_araligi": 1.05},
  {"tur": "metin", "x": 8, "y": 90, "metin": "12 Mart 2027, 19.00", "boy": 1.8, "yazi": "WorkSans-Bold", "renk": "#c8102e"}
]}
```

Fotoğraf veya resim isteniyorsa `gorsel-video-uret`, şema için `svg-cizici`, veri grafiği için `matematik-grafik` veya `veri-analizi`. Yaşayan bir sanatçının tarzını veya bir markanın afişini kopyalama.
