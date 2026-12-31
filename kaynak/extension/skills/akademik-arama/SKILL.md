---
name: akademik-arama
description: "Akademik veritabanlarında yayın arar; atıf takibi yapar, açık PDF indirir, kaynakça tutar ve kaynak doğrular."
---

# Akademik arama

- Yayın, yazar, yıl, dergi, DOI ve atıf sayısını yalnızca araç sonucundan yaz. Bellekten kaynak ekleme. Bulamadıysan bulamadığını söyle.
- `veritabanlari` boş bırakılırsa erişilebilen hepsi taranır. Bir veritabanı hata verdiyse yanıtta adını ve nedenini söyle.
- Konuyu Türkçe ve İngilizce iki ayrı sorguyla ara. TR Dizin için Türkçe, uluslararası veritabanları için İngilizce sorgu kullan. Çin yayınları istenirse `cin` için Çince sorgu da yaz.
- Öz okumak tam metni okumak değildir. Yalnızca özden yazdığın bulguyu öyle belirt. Tam metin için `makale_indir`, ardından `pdf_metin_oku` kullan.
- Açık PDF yoksa `yayin_ayrinti` içindeki tam metin bağlantısını ver; kullanıcı kendi tarayıcısında kurum erişimiyle açar. Toplu indirme yapma.
- Metinde kullanacağın yayınları `kaynakca_ekle` ile ekle, metin içinde `[@kimlik]` yaz. `word_olustur` bunları atfa ve kaynakçaya çevirir.
- Alanı genişletmek için iyi bir yayının atıf yapanlarına ve kaynakçasına `atif_tara` ile bak.
- Belgenin kaynakçasını denetlemek için `kaynak_dogrula` aracına dosyayı ver; `kaynakca_ice_aktar` bunun için değildir.
- YÖK Ulusal Tez Merkezi'nin resmi API'si yoktur; tez için kullanıcıyı https://tez.yok.gov.tr adresine yönlendir. DergiPark dergileri TR Dizin, Crossref, DOAJ ve OpenAlex üzerinden taranır.
