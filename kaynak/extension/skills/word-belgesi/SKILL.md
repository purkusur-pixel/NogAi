---
name: word-belgesi
description: "Makale, rapor, tez bölümü veya bildiriyi Word (.docx) olarak yazar; metin içi atıf ve kaynakça ekler, stiller arasında çevirir."
---

# Word belgesi

- İçeriği Markdown olarak `word_olustur` aracına tek seferde ver. Başlık, yazar ve özeti kendi alanlarına yaz.
- Atıfı `[@kimlik]` veya `[@kimlik1; @kimlik2]` biçiminde yaz. Kimlikler `kaynakca_ekle` sonucundan gelir. Kaynakça bölümünü elle yazma, araç üretir.
- Araç sonucunda kaç atıf ve kaynak yazıldığı söylenir; buna güven. python-docx `paragraph.text` atıfları göstermez, belgeyi okumak için `from evren_sdk import docx_metni` kullan.
- Kullanıcının dergisi farklı biçim istiyorsa yazı tipi, punto ve satır aralığını ayarla.
- Yazar ve kurum adını kullanıcı söylemediyse boş bırak.
