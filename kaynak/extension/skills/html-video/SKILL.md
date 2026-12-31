---
name: html-video
description: "HTML ve CSS sahnesinden video yapar (mp4, webm, gif): hareketli yazı, tanıtım, açıklama, sosyal medya videosu, hareketli grafik. Kullanıcı 'video yap', 'animasyonlu tanıtım', 'reels', 'hareketli grafik' isteyince kullan. Var olan videoyu kesmek veya altyazılamak için değil."
---

# HTML'den video

1. `html_video_basla` ile klasör aç. `index.html` dosyasını oku.
2. Önce kısa bir akış yaz: her sahnede tek fikir, kaç saniye, ekranda hangi sözler. 15 saniyelik video 3-4 sahnedir.
3. `index.html` dosyasını düzenle. Renk ve yazı tipini konuya göre seç, şablonu olduğu gibi bırakma.
4. `html_video_denetle` çağır. Hataları düzelt, kareler görselini incele: taşma, boş ekran, üst üste binme, yarım kalmış geçiş var mı. Şüpheli anı `anlar` ile yakından iste.
5. Temizse `html_video_isle`. Uzun videoda önce `kalite: "taslak"` ile dene.

## Sahne kuralları

- Ana öğede `data-composition-id`, `data-start="0"`, `data-duration` (saniye), `data-width`, `data-height` ve `data-no-timeline` bulunur.
- Zamanı olan her öğe `class="clip"`, `data-start`, `data-duration` ve benzersiz bir `id` taşır. Sahneler art arda gelir: birinin bittiği saniyede öbürü başlar. Ana öğenin süresi sahnelerin toplamıdır.
- Hareket yalnızca CSS `@keyframes` ile yapılır. `animation-delay`, öğenin **içinde durduğu sahnenin başından** sayılır; videonun başından değil. `both` yaz ki öğe girmeden önce görünmesin.
- JavaScript ile zamanlayıcı, rastgele sayı, tarih, internetten dosya ve `infinite` kullanma. Aynı sahne her seferinde aynı videoyu vermelidir.
- Görselleri klasöre kopyala ve göreli yolla kullan. İnternetten görsel gerekiyorsa lisansını denetle, kaynağını yaz.
- `<video>` ve `<audio>` öğesi koyma. Sesi `html_video_isle` aracının `ses` alanıyla ekle; süre videoya göre kesilir. Seslendirme gerekiyorsa sesi önce video-studyo skill'i ile üret, sahne sürelerini ona göre ayarla.

## Görünüm

- İlk karede başlık görünür olsun; boş ekranla başlama.
- 1920x1080'de gövde yazısı en az 40 px, başlık 90 px üstü. Dikey videoda alt ve üst 200 px'i boş bırak.
- Ekranda aynı anda en çok 12-15 sözcük. Her yazı okunacak kadar kalsın: sözcük başına yaklaşık 0,35 saniye, en az 1,5 saniye.
- Giriş hareketi 0,4-0,8 saniye. Her öğeyi oynatma; hareketi önemli olana ayır.
- Sayı ve grafiklerde kullanıcının verisini kullan, uydurma.
