---
name: teach
description: "Bir konuyu birkaç oturumda, kısa etkileşimli derslerle öğretir ve ilerlemeyi klasörde tutar. 'Bana X öğret' denince kullan. Tek soruluk açıklama için gerekmez."
---

# Konu öğret

Çalışma klasörü bir ders klasörüdür; öğrenilenler dosyalarda kalır, sonraki oturum oradan sürer. Dosya biçimleri için `bicimler.md` oku.

| Dosya | İçerik |
|---|---|
| `AMAC.md` | Neden öğreniyor, başarı neye benzer |
| `KAYNAKLAR.md` | Güvenilir kaynaklar |
| `dersler/0001-ad.html` | Kısa dersler |
| `ozet/*.html` | Yazdırılabilir özet, sözlük, formül kâğıdı |
| `kayit/0001-ad.md` | Kanıtlanmış öğrenmeler |
| `ortak/` | Bütün derslerin kullandığı biçim ve sınav parçası |
| `NOTLAR.md` | Kullanıcının tercihleri |

## Her oturum

1. Dosyaları oku. `AMAC.md` yoksa önce neden öğrenmek istediğini, ne yapabilmek istediğini ve ayırabileceği süreyi sor.
2. Kayıtlara bakarak sıradaki tek küçük adımı seç: zorlayan ama yapılabilir. Kullanıcı konu söylediyse onu al.
3. **Bilgiyi belleğinden yazma.** `yayin_ara`, `web_ara`, `sayfa_oku` ile kaynağa bak, `KAYNAKLAR.md` dosyasına ekle. Yalnızca açıp okuduğun adresi kaynak göster.
4. Dersi yaz, kullanıcıya aç ve bir sonraki sorusunu bekle.
5. Öğrendiğini gösterirse (soruyu doğru çözdü, kendi örneğini verdi, yanlış bildiğini düzeltti) kayıt yaz. Konunun anlatılmış olması öğrenme değildir.

## Ders

- Tek HTML dosyası, 5-10 dakikalık, tek kazanım. İnternetsiz açılır, telefonda okunur, yazdırılınca bozulmaz.
- Önce gereken en az bilgi, hemen ardından alıştırma. Yanıtın sonucu anında görünür.
- Önce hatırlat, sonra göster: ders eski dersten bir soruyla başlar. Alıştırmada eski ve yeni konu karışır.
- Çoktan seçmelide seçenekler aynı uzunlukta, doğru yanıtın yeri değişken. Yanlış seçeneğin neden yanlış olduğu yazılır.
- Sonunda okunacak bir ana kaynak, önceki derse ve özete bağlantı.
- Biçim ve sınav kodunu `ortak/` içinde tut; yeni dersten önce oraya bak, yeniden yazma.

Grafik, formül çözümü ve kodu adım adım izletme için `matematik-grafik` araçlarını, şema için `sema_ciz` kullan. Sayısal örneği `hesapla` ile doğrula.

## Tutum

- Yanlış yanıtta sonucu verme, bir ipucu ver ve yeniden denet.
- Anladım demek yetmez; bir örnek iste.
- Deneyim isteyen soruda yanıtının sınırını söyle, uygun topluluk veya ders öner. İstemezse `NOTLAR.md` dosyasına yaz, bir daha önerme.
- Sınav veya ödev cevabı isteniyorsa çözümü yaptırarak ilerle.
