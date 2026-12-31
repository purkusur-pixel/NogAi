---
name: theme-factory
description: "Site, HTML rapor, sunu veya PDF'e uyumlu renk ve yazı teması verir. 10 hazır tema var, kurum renginden yenisi üretilir. Görünüm düzgünleşsin, tema, renk istendiğinde kullan."
---

# Tema uygula

Temalar: okyanus, gunbatimi, orman, sade, altin-saat, buz, col-gulu, teknoloji, botanik, gece.

1. Kullanıcı tema söylemediyse konuya uygun iki üç tanesini `tema_onizle` ile göster ve sor. "Sen seç" derse seç, nedenini bir cümleyle yaz.
2. Kurum rengi varsa `tema_olustur`. Renk kodunu tahmin etme; kullanıcıdan veya kurumun kılavuzundan al.
3. `tema_uygula` çağır ve sonucu kullan:
   - **Site ve HTML:** çıkan CSS dosyasını projeye koy, sayfadan bağla. Yeni biçimlerde `var(--ana)`, `var(--yuzey)` gibi değişkenleri kullan, elle renk kodu yazma. Eski biçimdeki sabit renkleri de değişkenlere çevir.
   - **Sunu:** `slayt_olustur` için verilen `tema` değeri.
   - **PDF:** `pdf_olustur` için verilen `renk` değeri.
   - **Grafik:** verilen grafik renkleri, sırasıyla.
4. Sitede sonucu `site_dene` veya `site_onizle` ile gör.

Okunurluk oranları hesapla sağlanır; rolleri kendin değiştirirsen metin için en az 4.5 oranını koru. Açık ve koyu görünüm birlikte isteniyorsa iki CSS dosyası üret, koyu olanı `prefers-color-scheme: dark` içine al.

Yalnızca renk ve yazı değişir. Metne, sayfa düzenine ve logoya dokunma.
