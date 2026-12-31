---
name: egitim-araclari
description: "Öğretmenler için ücretsiz araçlar. Google Forms anketini veya testini tek seferde kuran kod ve nereye yapıştırılacağının tarifi; sorulardan Word, PDF, web testi, Kahoot, Wayground (Quizizz), Anki, Moodle, H5P ve Scratch dosyası; GeoGebra, Desmos, Colab ve Excalidraw dosyası; hangi aracın ücretsiz olduğu."
---

# Eğitim araçları

| İstek | Araç |
|---|---|
| Google anketi, form, puanlı test | `google_form_betigi` |
| Sınav kâğıdı, yarışma, kart, soru bankası, web testi, Scratch oyunu | `soru_dosyalari` |
| GeoGebra, Desmos, Colab, Excalidraw | `arac_dosyasi` |
| "Hangi aracı kullanayım", "ücretsiz mi" | `egitim_araci_bul` |

Eksik ayrıntı için kullanıcıyı bekletme: sınıf düzeyine uygun soruları kendin yaz, varsayımını söyle. Aynı sorular birden çok yere gidecekse listeyi çalışma klasöründe `sorular.json` dosyasına yaz ve iki araca da `sorular_dosyasi` ile ver.

## Soru yazarken

- Doğru yanıtı kendin çöz ve denetle; emin olmadığın bilgiyi soru yapma. `dogru` için seçenek metnini aynen yaz.
- Doğru şıkkın yerini dağıt, hep A olmasın. Şıkların uzunluğu benzer olsun.
- `bolum` yeni sayfa açar. Yanıta göre bölüme gitme (`yonlendir`) yalnızca ankette olur.
- Kahoot sınırı: soru 120, seçenek 75 karakter, en çok 4 seçenek. Araç uymayanları dosyaya koymaz ve listeler; bunları kullanıcıya söyle veya kısaltıp yeniden üret.
- Ankette ad, e-posta, sağlık gibi kişisel bilgi sorma; kullanıcı isterse sor ve açıklamaya toplama amacını yaz. Bilimsel araştırma anketinde onam metnini ve etik kurul iznini hatırlat.

## Google Forms kurulumu

1. `google_form_betigi` çağır. Kurulum sayfasını ve adımları kısaca ver.
2. Kullanıcı "nerede", "göster" derse veya baştan gösterilmesini istediyse ve `tarayici` skill'i açıksa: `tarayici_kullan` ile `https://script.new` aç. Google girişini kullanıcı yapar.
3. "Girdim" deyince `url` vermeden `alanlar` ile sayfaya bak. Aracın verdiği seçiciler tahminidir; sayfada yoksa `alanlar` sonucundakini kullan.
4. O anki adımı `isaretle` ile göster: `{"eylem": "isaretle", "secici": "…", "deger": "1. Kodu buraya yapıştırın"}`. Tek seferde tek adım; sonrakine geçerken önce `isaret_sil`. Sonra `ekran_goruntusu` ile işaretin doğru yerde olduğuna bak.
5. İşaret yalnızca NogAi'nin açtığı pencerede görünür. Pencere yoksa veya Google orada girişe izin vermezse adımları yazıyla tarif et, kurulum sayfasındaki çizimi göster.

İzin ekranında onayı kullanıcı verir; sen basma. "Çalıştır" düğmesine yalnızca kullanıcı isterse bas. Betik her çalıştırmada yeni form açar; düzeltme için ya formu elle düzenlesin ya da eskisini silip yeniden çalıştırsın. Formu kurduğunu söyleme: form, kullanıcı kodu çalıştırınca oluşur.

Öteki sitelerde de aynı yol geçerli: "Kahoot'ta nereye yükleyeceğim" denirse sayfayı aç, girişi kullanıcı yapsın, düğmeyi `isaretle`.

## Dosyalar

- **GeoGebra** `komutlar`: İngilizce komut adları, `["a = Slider(-5, 5, 0.1)", "f(x) = a x^2", "A = (1, f(1))", "SetColor(f, \"Blue\")"]`. Önce kaydırıcılar, sonra onlara bağlı nesneler.
- **Desmos** `ifadeler`: LaTeX, `["y=a\\left(x-h\\right)^{2}+k", "a=1", "h=0", "k=0"]`.
- **Colab** `hucreler`: `[{"metin": "## Veri"}, {"kod": "import pandas as pd"}]`.
- **Excalidraw**: kutular ve oklar; yerleşimi araç yapar.
- **Web testi** not vermek için değildir, yanıtlar sayfada görünür.

## Başka skill'in işi

| İstek | Skill |
|---|---|
| Anlatım videosu, MP4 animasyon | `video-studyo`, `python-araclari` |
| Matematik çözümü, etkileşimli grafik, simülasyon sayfası | `matematik-grafik` |
| Slayt | `slayt-olustur` |
| Rapor, ders notu | `word-belgesi`, `pdf-olustur`, `belge-sablonlari` |
| Şema, zihin haritası (SVG) | `svg-cizici` |

## Araç önerirken

`egitim_araci_bul` sonucundaki sınırları da yaz. "Denetlendi" yazmayan ücret bilgisini kesinmiş gibi söyleme. Üniversite için Canva Education kapsam dışıdır ve Kahoot'un ücretsiz oyuncu sınırı daha düşüktür. Acil durumda araç önerme, 112'yi aramasını söyle.
