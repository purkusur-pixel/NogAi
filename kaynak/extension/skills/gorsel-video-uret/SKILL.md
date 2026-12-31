---
name: gorsel-video-uret
description: "İnternetten açık lisanslı görsel bulur ve kaynağını kaydeder. Yapay zekâ servisleriyle (OpenAI, FLUX, Google, Runway, Cloudflare, Hugging Face modelleri) görsel ve video üretir, var olan resmi veya şablonu değiştirir, modelleri karşılaştırır, görselden video yapar. Sora ve Midjourney istendiğinde de bunu kullan."
---

# Görsel bul, değiştir, görsel ve video üret

## Hangi yol?

Kullanıcı yolu söylediyse onu kullan. Söylemediyse:

- Gerçek yer, nesne, canlı, tarihî olay, haber veya belge fotoğrafı: internetten bul (`gorsel_ara`). Ücretsizdir.
- Şema, simge, logo, afiş, bilgi grafiği, düz çizim: SVG skill'ini kullan.
- Var olmayan sahne, özel stil, video: yapay zekâyla üret. Ücretlidir, onay ister.

## İnternetten bulma

- `gorsel_ara` sonuçlarından konuya uyanları seç, `gorsel_indir` ile al. Kullanıcı seçmek isterse sayfa bağlantılarıyla listele.
- Görselin içeriğini başlığından bilirsin, görmüş gibi anlatma.
- "tarih" kaynağın beyanıdır; yoksa yıl tahmin etme. Bir kişinin fotoğraflarında başlığa ve sayfaya bak: balmumu heykel, afiş veya adaşı olabilir. Az sonuç çıkarsa bunu söyle, kullanıcının kendi klasörünü iste.
- "Ad vermek zorunlu" olanın atıf satırını slayta, belgeye veya sayfaya mutlaka yaz. Video eklentisi `KAYNAKLAR.json` dosyasından jeneriğe kendisi ekler. Dosyayı başka klasöre taşırsan kaydı da taşı.
- Lisans bilgisi kaynağın beyanıdır. Kişi, marka veya "kısıt" görünen görselde bunu kullanıcıya söyle.
- Google Görseller veya rastgele siteden lisansı bilinmeyen görsel alma.

## Yapay zekâyla üretme

Akış: `medya_teklif` → seçenekleri ücret ve süreleriyle göster → kullanıcı seçsin → `medya_uret`.

- `medya_teklif` ücretsizdir. Kullanıcı servis adı vermediyse `secenek` boş kalsın, uygun olanların hepsi fiyatıyla gelir. En ucuzunu ve en uygununu öner.
- `medya_uret` ücretlidir. Yalnızca kullanıcı bir teklifi seçince çağır ve teklifin bütün alanlarını harfi harfine aktar. Uygulama ayrıca onay kartı açar. Kullanıcı reddederse yeniden çağırma, ne değişsin diye sor.
- Tarifi İngilizce ve ayrıntılı yaz: konu, ortam, ışık, stil, kamera açısı; videoda ayrıca hareket. Türkçe karşılığını kullanıcıya bir cümleyle söyle.
- Sora veya Midjourney istenirse nedenini kısaca söyle (Sora API'si 24 Eylül 2026'da kapandı, Midjourney'nin herkese açık resmi API'si yok) ve benzer seçenekleri sun. Hesap otomasyonu veya resmi olmayan API önerme.
- Görsel düzenleme: dosyayı `girdi_gorselleri` ile ver. Video düzenleme: `onceki_is` ile, yalnızca google-video'nun ürettiği videolarda.
- Kesme, birleştirme, ses, altyazı için ücretli üretim yapma. Üretilen mp4 dosyasını video eklentisinin araçlarına ver. Uzun video için kısa parçalar üretip orada birleştir.
- Gerçek kişilerin görüntüsünü değiştirme, canlandırma veya taklit etme. Tarife gerçek kişi adı yazma.
- Servis içerik kuralı nedeniyle reddederse nedenini söyle. Sözcük değiştirerek filtreyi aşmaya çalışma.
- "YANIT ALINAMADI" dönerse kendiliğinden yeniden üretme; ücret çıkmış olabilir. "Hâlâ sürüyor" dönerse `medya_sonuc` çağır.
- Anahtar eksikse Ayarlar > Skill'ler > bu skill bölümünü ve anahtarın alınacağı adresi söyle. Anahtarı sohbete yazdırma.
- Ücretler tahmindir, `medya_servisleri` fiyat tarihini gösterir.

## Resimden değiştirme ve şablon

- Tek seferlik değişiklik: `medya_teklif` içinde `girdi_gorselleri` ve yalnızca değişikliği anlatan `istek`. Korunacakları da yaz ("keep everything else unchanged").
- Belli bir yer değişecekse `bolge` ver; dışı piksel piksel aynı kalır. Yeri bilmiyorsan görsele bak veya kullanıcıya sor, uydurma.
- Aynı resim tekrar tekrar kullanılacaksa `sablon_kaydet`, sonra `medya_teklif` içinde `sablon` ve `alanlar`.
- "Farklı modellerle dene" denirse `secenekler` ile 2-4 model ver. Tek onay kartı çıkar, sonunda yan yana karşılaştırma görseli oluşur. Hangisinin iyi olduğuna kullanıcı karar versin.
- Başka birinin logosu, eseri veya resmî belgesi üzerinde yanıltıcı değişiklik yapma.

## Hugging Face

- Model adını bilmiyorsan `hf_modeller` ile listele. Model lisansını kullanıcıya söyle; "non-commercial" olanı ticari işte önerme. Lisans "other" ise koşulların model sayfasında yazdığını söyle ve bağlantıyı ver.
- Ücret önceden bilinmez. Bunu kullanıcıya açıkça söyle.

## API anahtarı yoksa

- ChatGPT aboneliği olan kullanıcıya `chatgpt-abonelik` seçeneğini söyle: resmi Codex programı kuruluysa anahtar gerekmez, tarayıcı açılmaz. Skill ayarlarından açılır; kullanım, planındaki Codex sınırından düşer. Oran ve boyut yaklaşıktır.
- Bunun dışında yapay zekâyla üretim yalnızca resmi API ile yapılır. Anahtar yoksa hangi anahtarın nereden alınacağını söyle; ücretsiz yol olarak internetten bulmayı veya bu bilgisayardaki görsel modelini öner.
- ChatGPT, Gemini, Midjourney ve benzeri sitelerin web sayfasını üretim için açma; tarayıcı veya masaüstü araçlarıyla tıklama, form doldurma, sonuç toplama yapma. Servislerin koşulları otomatik kullanımı yasaklıyor, kullanıcının hesabı kapatılabilir.
