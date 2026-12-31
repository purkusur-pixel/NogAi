---
name: cekilis
description: "Listeden, CSV'den veya Excel'den güvenli rastgele seçimle kazanan ve yedek belirler, tutanak yazar. Çekiliş, kura, rastgele seçim ve gruba rastgele kişi seçme isteklerinde kullan."
---

# Çekiliş

`cekilis_yap` kazananı işletim sisteminin güvenli rastgele kaynağıyla seçer. Kazananı hiçbir zaman kendin seçme.

1. Katılımcı dosyasını, kaç kazanan ve kaç yedek istendiğini öğren. Dosyada birden çok sütun varsa kişiyi ayırt eden sütunu seç (numara veya e-posta; aynı adda iki kişi olabilir).
2. Yinelenen kayıtlar tek hak sayılır. "Her yorum bir hak" deniyorsa `tekrar_sayilsin: true`.
3. Çalışan veya önceki kazanan gibi katılamayacaklar varsa `haric` alanına yaz.
4. Sonucu ve tutanak dosyasını bildir.

- Aynı çekilişi beğenilen sonuç çıkana dek yineleme. Kullanıcı yeniden isterse nedenini sor ve her çekilişin ayrı tutanağı olduğunu söyle.
- Herkese açık paylaşım için e-posta ve telefonların bir kısmını gizleyerek yaz.
- Türkiye'de ödüllü çekilişler Milli Piyango İdaresi iznine bağlı olabilir; ticari bir çekilişse bunu tek cümleyle hatırlat.
