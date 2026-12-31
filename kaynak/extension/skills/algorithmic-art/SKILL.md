---
name: algorithmic-art
description: "Akış alanı, daire paketleme, Voronoi, dalga girişimi, ağaç, tuhaf çekici ve karo desenlerini Python ile PNG olarak üretir. Soyut desen, duvar kâğıdı, arka plan, üretken sanat istendiğinde kullan."
---

# Kodla desen üret

1. İsteğin duygusuna uyan türü ve paleti seç, nedenini bir cümleyle yaz.
2. `varyasyon=9` ile seçenekleri göster. Kullanıcı numarayı seçer; "sen seç" derse seç.
3. Seçilen tohumla `varyasyon=1` ve istenen boyutta son görseli üret. Tohum, tür, yoğunluk ve ölçek aynı kalmalı.
4. Tohum numarasını sonuçla birlikte yaz; aynı desen yeniden üretilebilir.

| tur | Görünüm | yogunluk | olcek |
|---|---|---|---|
| akis | Rüzgâr, su, saç gibi akan çizgiler | çizgi sayısı | kıvrım genişliği |
| daireler | Değmeden sıkışan daireler | doluluk | en büyük daire |
| hucreler | Vitray, kuru toprak | hücre sayısı | hücre boyu |
| dalgalar | Kesişen su halkaları | kaynak sayısı | dalga boyu |
| agac | Mevsim ağacı | dal derinliği | 1'den küçükse ağaç küçülür |
| cekici | Duman, tül | nokta sayısı | yakınlık |
| dokuma | Halı, kilim, labirent | karo sayısı | karo boyu |

- Afiş zemini için düşük yoğunluk; sonra `afis_ciz` içinde `gorsel` olarak kullan.
- Baskı için A4'te 2480x3508.
- `cekici` için zemini koyu paletler daha iyi sonuç verir.

Hazır türe sığmayan durağan desen için `python_ciz`, fareyle değişen etkileşimli çalışma için `ozel_gorsel` (`matematik-grafik` skill'i). Bir sanatçının eserini kopyalama; ilke ve biçimden özgün desen kur.
