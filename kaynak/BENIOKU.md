# NogAi Studio

VS Code'un açık kaynak kodundan (VSCodium 1.143, MIT) hazırlanmış, ajan odaklı Windows, Linux ve Mac uygulaması.

## Kurulum ve ilk açılış

1. Bilgisayarınıza uygun dosyayı kurun. Yeni sürüm eskisinin üzerine kurulur; ayarlar, anahtarlar, sohbetler ve skill'ler korunur.
   - **Windows:** `NogAiStudio-Kurulum-1.19.1.exe` dosyasını çalıştırın. Yönetici yetkisi istemez. Eski sürümün üzerine kurulur; ayarlar, anahtarlar, sohbetler ve skill'ler korunur. Dosya imzalı olmadığı için Windows SmartScreen uyarabilir: **Ek bilgi > Yine de çalıştır**.
   - **Ubuntu 22.04+ / Debian 12+ (64 bit Intel/AMD):** dosyanın olduğu klasörde `sudo apt install ./NogAiStudio-1.19.1-linux-x64.deb` yazın. Uygulama menüde **NogAi Studio**, terminalde `nogai-studio` adıyla açılır. Kaldırmak için `sudo apt remove nogai-studio`.
   - **Mac (macOS 14+):** M serisi işlemcide `mac-arm64`, Intel'de `mac-x64` `.dmg` dosyasını açıp **NogAi Studio**'yu yanındaki Applications kısayoluna sürükleyin. Uygulama Apple'a onaylatılmadığı için ilk açılıştan önce Terminal'de bir kez şunu çalıştırın: `xattr -dr com.apple.quarantine "/Applications/NogAi Studio.app"`. Komut yalnızca bu uygulamanın "internetten indi" işaretini kaldırır.
2. Ajan ekranında iki yoldan birini seçin: **API anahtarı gir** (model internette çalışır) veya **Bu bilgisayarda çalıştır** (ücretsiz, model bilgisayarınıza iner). İkisi de hazırsa mesaj kutusundaki **API / Yerel** seçimiyle geçiş yaparsınız (bkz. [Ana model](#ana-model)).
3. Sol alttaki klasör adına basıp çalışacağınız klasörü açın. İlk seferde **Bu klasöre güven** demeniz istenir.

## Tek ekran

Uygulama her zaman tek ekranla açılır: solda projeleriniz ve altlarında sohbetleri, ortada seçili sohbet, altta yazma kutusu. Ekran siz istemeden değişmez.

- **Projeler** daha önce açtığınız klasörlerdir. Bir projeye tıklayınca sohbetleri görünür; bir sohbete tıklayınca o klasör ve sohbet açılır.
- Üstteki büyüteç bütün sohbetlerde arar. Satırdaki üç noktayla sohbet adlandırılır, Markdown olarak kaydedilir veya silinir.
- **Araçlar** kapalı gelir: Literatür, Kaynakçam, Makale, Veri analizi, Proje gereksinimleri.
- Sağ üstte sohbet menüsü (çalışma biçimi de burada), terminal ve dosyalar vardır. Dosyalar sağda, terminal altta açılır.
- Boş sohbette **Örnekler** düğmesi, skill'lerle gelen hazır istemleri türlerine göre gösterir. Birine tıklayın, parantezli yerleri doldurup gönderin.
- Mesaj kutusunda dosya ekleme, model, **Akademik / Kod** ve **Turbo** bulunur.
- İş sürerken dönen dört nokta, o an ne yapıldığı ve geçen süre yazar.
- Tema: **Ayarlar > Ajan ve görünüm > Tema** (Koyu, Açık, Windows'un ayarı veya diğer temalar).
- Uygulamada tek ekran vardır: ajan ekranı. Dosyalar ajanın sağında, terminal altta açılır. Kod düzenleyicisi düzeni, dosya gezgini ve Git paneli yoktur.

- **Literatür:** veritabanlarını birlikte arar, aynı yayınları birleştirir.
- **Kaynakçam:** açık klasörün kaynakçası (`kaynakca.json`). APA, IEEE, Vancouver, Chicago, MLA ve Harvard arasında geçiş; `.bib`, `.ris` ve makaleden içe aktarma; metin, BibTeX, RIS olarak kaydetme.
- **Makale:** Word makalesini izlenen değişikliklerle düzeltir, tutarlılığını denetler, hakem yorumlarına göre revizyon ve yanıt mektubu hazırlar. Özgün dosyaya dokunmaz, kopyasını yazar.
- **Veri analizi:** seçtiğiniz dosyalardaki tabloları birlikte tanır, aralarındaki bağlantıları bulur, verinin konusunu metin kutusuyla sorar. CSV, Excel, SPSS, SQLite ve Word tablolarında istatistik, grafik, sınıflandırma, regresyon, kümeleme. Sayılar bilgisayarınızda hesaplanır, modele tahmin ettirilmez.
- **Dosyalar:** klasördeki dosyalar ve sağda önizleme. `.svg` dosyaları yandaki çizim ekranında açılır.
- **Proje gereksinimleri** (Kod): eksik eklenti, program ve modüller. Eklentiler Open VSX kataloğundan kurulur.
- **Paket güvenliği** (Proje gereksinimleri sayfasında): pip, npm ve NuGet paketlerinin bilinen açıklarını gösterir, seçtiklerinizi onayınızla günceller. Önce yedek alır; **Son güncellemeyi geri al** ile dönülür.

## Ana model

Ana modeli siz seçersiniz; Evren API, öteki API'ler, yerel modeller ve komutla çalışan programlar aynı yere oturur. Sohbet, skill'ler, dosyalar ve onaylar hepsinde aynıdır.

Uygulama içi kılavuz: **Ayarlar > Kılavuz** (karşılaştırma, kurulum adımları, model tablosu, gizlilik, sorun giderme).

| Yol | Nasıl |
|---|---|
| Yerel (bu bilgisayarda) | [Ollama](https://ollama.com/download) kurulur, **Ayarlar > Model ve API > Yerel** sayfasından belleğinize uygun model indirilir ve **Ana model yap** denir. LM Studio gibi OpenAI uyumlu yerel sunucular da bağlanır |
| API anahtarı | Evren, OpenAI, Gemini, Claude, DeepSeek, Groq, Mistral, xAI Grok, Together AI, Cerebras, Hugging Face, OpenRouter, bilgisayarınıza kurduğunuz OmniRoute geçidi veya sizin eklediğiniz OpenAI uyumlu adresler (**Başka bir API ekle**, sayı sınırı yok) |
| Kendi aboneliğiniz | ChatGPT Codex, Antigravity CLI (Gemini) veya GitHub Copilot CLI. Program bilgisayarınızda kuruludur, modeli internettedir. Programı kendi resmi sayfasından kurar, girişi kendi ekranında yaparsınız |

**Komutla çalışan programlar:** ChatGPT için `codex`, Gemini için `agy`, Copilot için `copilot`. Bunları **Ayarlar > Model ve API** sayfasındaki düğmelerle kurar, girişini oradan başlatırsınız.

**Evren anahtarınız yoksa:** ana model yine çalışır. Yazı okuma, ses, çeviri gibi yan işler için **Ek işler > Sağlayıcı** bölümünden anahtarı olan başka bir servisi seçin.

NogAi Studio programı olduğu gibi çalıştırır; giriş belgenizi okumaz. Dosya ve komut işleri yine NogAi Studio'nun onayından geçer. Program çalışmazsa ücretli API'ye geçilmez.

Kullanım, o programın kendi sınırlarına ve koşullarına bağlıdır.

### Claude Desktop'ta NogAi skill'leri

NogAi Studio içinde Claude yalnızca API anahtarıyla çalışır. Claude aboneliğiniz varsa ters yönden bağlanın: Claude Desktop'ta yazarsınız, işi NogAi'nin skill'leri yapar.

1. [Claude Desktop](https://claude.com/download) programını kurup hesabınızla girin.
2. NogAi Studio'da **Ayarlar > Claude Desktop** sayfasını açıp **Claude Desktop'a ekle** deyin.
3. Claude Desktop'ta açılan pencerede yüklemeyi onaylayın. Pencere gelmezse Claude Desktop'ta **Settings > Desktop app** bölümünü açıp **Extensions** yanındaki **Manage** düğmesine basın (menüde **Extensions** satırı varsa doğrudan onu seçin), İndirilenler klasöründeki `NogAi-Studio-Claude-Desktop.mcpb` dosyasını sayfaya sürükleyin ve **Install** deyin. **Extensions** görünmüyorsa kurumunuz eklentileri kapatmış olabilir.
4. Claude Desktop'ta “NogAi skill'lerimi listele” yazın.

NogAi Studio açık olmalıdır. İşler NogAi Studio'da açık olan klasörde yapılır. Turbo bu yoldan geçerli değildir. Dosya değiştirme, komut ve internete gönderme NogAi Studio penceresinde onayınıza gelir. Okunan dosyaların metni Claude Desktop'taki sohbete gider. Bağlantıyı aynı sayfadan istediğiniz an kapatırsınız.

### Yerel çalışma

- Ollama çoğu bilgisayarda modeli 4 bin token bağlamla açar; bu, ajana yetmez. **Ana model yap** modeli 16 bin token ile hazırlar, yeniden indirme olmaz. 12, 32 ve 64 bin de seçilebilir.
- Yerel kipte özet, çeviri ve görsel okuma da bilgisayarınızda kalır. Ses, OCR ve iş bölümü, **Ek işler internetteki API'yi kullanabilsin** kutusunu işaretlerseniz API'ye gider.
- Web araması, akademik veritabanları ve kendi anahtarını isteyen skill'ler yerel kipte de internete bağlanır.
- Adı `cloud` ile biten Ollama modelleri internette çalışır, yerel sayılmaz.
- Küçük modeller büyük modellerden daha çok hata yapar. Uzun ve çok adımlı işte API'yi seçin.

### Model ekle

**Ayarlar > Model ekle** sayfasında üç yol vardır. Eklenen modeller sohbet kutusundaki listede, Ek işler'de ve iş bölümünde seçilebilir.

- **Hugging Face'ten ekle:** model Hugging Face'in sunucu ortaklarında çalışır, kullanım kendi hesabınızdan ücretlendirilir. **Anahtar al** düğmesi gereken izin seçili olarak anahtar sayfasını açar. Aynı anahtarı görsel ve video skill'i de kullanır.
- **Bilgisayarıma indir:** GGUF biçimindeki modeller [Ollama](https://ollama.com/download) programıyla bilgisayarınızda çalışır, kredi harcamaz. Dosya boyutu belleğinizle karşılaştırılır.
- **Kendi modelimi oluştur:** seçtiğiniz modele kalıcı yönerge ve sıcaklık verip yeni adla kaydedersiniz. Model yeniden eğitilmez.

### Görsel modeli

**Ayarlar > Görsel modeli** sayfasının üstünden **API** veya **Yerel** seçilir. İkisi de isteğe bağlıdır; sohbette istenen görseller de bu seçime uyar.

- **API:** Cloudflare, FLUX (Black Forest Labs), OpenAI, Google veya Hugging Face. Kendi anahtarınızı girersiniz; ücret üretmeden önce onayınıza gelir. Ekran kartı gerekmez. Ölçü burada da serbestçe yazılır; servis o oranda çizemiyorsa sonuç kesilerek veya boşluk doldurularak tam ölçüye getirilir. Çeşit ve şablon dosyası burada da çalışır: en çok 20 çeşidin toplam ücreti tek kartta gösterilir ve tek iş harcama sınırınız toplama uygulanır.
- **Yerel:** görselleri kendi bilgisayarınızda üretir ve kendi görsellerinizle model eğitir. Kredi harcamaz. Aşağıdaki maddeler yerel yol içindir.

- **Kurulum:** FLUX.2 klein 4B veya SDXL yanındaki **Kur ve indir** düğmesi ComfyUI'yi, PyTorch'u ve modeli hazırlar. Yaklaşık 10 GB ortam, 7-8 GB model yer kaplar. ComfyUI kuruluysa **Model klasörü** olarak onun `models` klasörünü seçin; oradaki aynı modeller yeniden indirilmez.
- **Üret:** Türkçe yazarsınız, istem Ek işler'deki modelle İngilizceye çevrilir. Tırnak içindeki yazılar aynen kalır. Görseller çıktı klasörüne yazılır.
  - **Biçim:** en ve boy piksel olarak yazılır (16-8192, örneğin 230 × 500 veya 4000 × 200) ve dosya tam o ölçüde çıkar. Hazır oranlar listededir, **Listeye ekle** kendi ölçünüzü saklar, **Fotoğrafla aynı** eklenen görselin ölçüsünü alır.
  - **Çeşit:** istemi bir kez yazarsınız, her çeşit sırayla ayrı görsel olur (sarı, siyah, benekli kedi). Üretim sürerken metin kutusu o an çizilen çeşidi gösterir; başka sayfada çalışabilirsiniz. Bir çeşit üretilemezse sıradakine geçilir. Çeşit metinleri iki yoldan gelir:
    - **Model yazar:** Çeşitler kutusunu doldurun veya boş bırakın; eksikleri Ek işler'deki model yazar.
    - **Şablon dosyası:** **Çeşitleri şablon dosyasından al** kutusunu işaretleyin. Dosyadaki listeleri `extension/python/evren_istem.py` istemlere çevirir, model gerekmez. **Örnek: çeşitler** ve **Örnek: duygular** düğmeleri hazır dosyayı kaydedip açar (`extension/sablonlar`). Aynı Python dosyası komut satırında da çalışır: `python evren_istem.py cesit-sablonu.txt "sevimli bir kedi"`.
  - **Şablon görselleri:** birden çok eklenir. FLUX.2 klein aynı anda en çok 4 görsele bakar. **Asset şablonu olarak böl**, içindeki her nesneyi bölge yapar; her bölge aynı en, boy ve büyüklükte yeniden çizilir ve parçalar aynı ölçüde tek sayfada da birleştirilir.
  - **Sonuç:** görsele tıklayınca tam ekran açılır, sağ tıklayınca **Kaydet**, **Referans olarak kullan**, **Yeniden çizerek büyüt** ve **Ayarlarını kullan** çıkar. **Önceki görseller** son 300 görseli listeler.
  - **Bölgeleri olduğu gibi ayrı PNG kaydet:** hazır sayfadaki çizimleri yeniden üretmeden keser.
  - **Arka planı saydam yap:** tek renk arka planı siler. Çizimin içinde kapalı kalan arka plan parçaları silinmez.
- **Eğit:** 15-30 görsel, bir ad ve bir tetik sözcüğü yeterlidir. Adım, boyut ve rank görsel sayısına ve ekran kartına göre seçilir; elle değiştirilebilir. Temel model değişmez, yanına LoRA eğitilir. SDXL ile eğitilen model SDXL'de, FLUX.2 klein Base ile eğitilen model iki FLUX sürümünde seçilir. ComfyUI bu eğitim özelliğini "deneysel" olarak sunar.
- **Ekran kartı:** NVIDIA (GTX 900 ve sonrası), Windows 11'de AMD Radeon RX 6000 ve sonrası, Intel Arc. Üretim için 8 GB, eğitim için 12 GB ekran kartı belleği ve 32 GB bilgisayar belleği önerilir. Uygun kart yoksa üretim işlemcide çok yavaştır, eğitim kapalıdır.
- **Motor açılmazsa:** en çok 8 dakika beklenir, sonra neden gösterilir. **Motor günlüğünü göster** düğmesi `%LOCALAPPDATA%\EvrenStudio\gorsel\motor.log` dosyasını açar. Sohbete "görsel motorunu teşhis et" yazarsanız **Görsel motoru teşhisi** skill'i sorunu arar; `evren-teshis.bat` aynı kontrolü uygulama dışında yapar.
- **Lisanslar:** ComfyUI GPL-3.0'dır; NogAi Studio ile dağıtılmaz, kullanıcı isteyince resmi adresinden iner ve ayrı program olarak çalışır. FLUX.2 klein 4B Apache 2.0, SDXL CreativeML Open RAIL++-M lisanslıdır. FLUX.1 dev, FLUX.2 dev ve FLUX.2 klein 9B başka bir lisansla yayımlandığından eklenmedi.
- Fotoğraflar yalnızca **Açıklamaları yapay zekâ yazsın** düğmesine basıp onaylarsanız bilgisayarınızdan çıkar.

### Modellerin iş bölümü

Büyük işlerde ajan, birbirini beklemeyen parçaları en çok altı alt işe ayırıp farklı Evren modellerine aynı anda yaptırır, sonra raporları birleştirir. "Bu üç makaleyi ayrı modellere incelet" gibi açıkça da isteyebilirsiniz. Yardımcı modeller dosya okur ve arama yapar; dosya değiştiremez, komut çalıştıramaz. **Ayarlar > Model ve API > Modeller iş bölümü yapsın** bölümünden kapatılır, hangi işin hangi modele gideceği oradan seçilir. İş bölümü süreyi kısaltır, toplam token kullanımını artırabilir.

### Krediyi az harcamak

- **Ek işler** (yazı okuma, ses tanıma, seslendirme, özet, çeviri) ayrı bir sağlayıcıya, varsayılan olarak Evren API'ye gider; modeli işe göre kendiliğinden seçilir. **Ayarlar > Model ve API > Ek işler** bölümünden değiştirilir.
- Skill araçlarının tanımı modele yalnızca o skill gerektiğinde gönderilir. Kullanmadığınız skill'i kapatmak sistem yönergesini de kısaltır.
- Uzayan sohbetin eski bölümü özetlenir, son iki tur olduğu gibi kalır.
- **NOGAI.md** proje hafızasıdır; kalıcı isteklerinizi bir kez yazarsınız.
- **Önce planı onayla** kipinde ajan planı siz onaylayana kadar hiçbir şeyi değiştirmez.
- Her yanıtın altında kullanılan token görünür. Günlük sınır konabilir.

## Haber ve sosyal medya

- "Bugün dünyada ne oldu?" yazınca Arap, Asya, Çin, Avrupa, Türkiye ve yerel haber kaynakları taranır, aynı olay birleştirilir, kaynak bağlantıları verilir. Günlük tarama isterseniz Windows Görev Zamanlayıcı'ya onayınızla eklenir.
- YouTube ve X resmi API ile aranır; ikisi de kendi anahtarınızı ister, X ücretlidir (okunan gönderi başına 0,005 dolar). Reddit, Instagram, Facebook ve Ekşi Sözlük araması kendi tarayıcınızda açılır, içeriği okunmaz. Güncel durum: **Ayarlar > Skill'ler > Sosyal medyada ara**.

## Gemini'ye sor

"Bunu Gemini'ye sor" yazmanız yeterlidir. Yazı `ciktilar/gemini-yanit.md` dosyasına kaydedilir ve ajan yanıtla işe devam eder.

- **API anahtarıyla:** **Ayarlar > Skill'ler > Gemini'ye sor** bölümüne Gemini API anahtarı girin. PDF, görsel, ses ve video da gönderilebilir.
- **Anahtarsız:** bilgisayarınızda kurulu Antigravity CLI kullanılır. Terminalde `agy` yazıp Google hesabınızla bir kez girin. Bu yolda metin ve Word dosyası gönderilir.

Gemini sitesini tarayıcıda açma özelliği 1.10.0'da kaldırıldı.

## Tarayıcıda birlikte çalışma

"kidr.ornek.edu.tr adresini aç, girişi ben yapacağım, sonra raporu dolduracağız" yazabilirsiniz.

1. NogAi, Edge'i kendi ayrı profiliyle açar. Pencere iş bitince de açık kalır.
2. Girişi siz yaparsınız ve "girdim" yazarsınız. NogAi şifre yazmaz ve okumaz.
3. NogAi aynı pencerede sürdürür: sayfayı okur, kutuları bulur, metinleri yazar. Kaydet ve Gönder düğmelerine siz isteyince basar.

**Uzun raporu tek seferde doldurma:** Örnekler > Rapor doldurma > "KİDR raporunu doldur" istemini seçip adresleri yazın. NogAi birim sitesini tarar, her başlığı doldurup ayrı ayrı kaydeder, raporu göndermez. İlk onayda **Bu sohbette hep izin ver** seçerseniz o sitede okuma, doldurma ve kaydetme bir daha sorulmaz. Gönder, Sil gibi düğmeler ve dosya yükleme her seferinde sorulur. İş kesilirse "devam et" yazın; kaydedilen başlıklar `rapor-ilerleme.md` dosyasındadır. Kaydedilen metinleri ve düzeyleri göndermeden önce siz okuyun.

Bir düğmeyi bulamazsanız "nerede, göster" yazın. NogAi yeri kırmızı çerçeveye alıp yanına "1. Buraya tıklayın" gibi bir yönerge koyar. Bu yalnızca NogAi'nin açtığı pencerede çalışır, kendi tarayıcınızda çalışmaz.

Pencereyi kapatırsanız oturum biter, yeniden giriş yapmanız gerekir. Sayfada okunan yazılar seçtiğiniz ana modele gider.

## Eğitim araçları

- **Google anketi veya testi:** "10 soruluk memnuniyet anketi hazırla, Google Forms için" yazın. NogAi kodu ve kurulum sayfasını verir. Kodu `script.new` sayfasına yapıştırıp Çalıştır'a basınca form sizin Google hesabınızda oluşur. Yerini bulamazsanız "göster" yazın.
- **Aynı sorulardan birçok dosya:** Word, PDF, web testi, Kahoot, Wayground (Quizizz), Anki, Moodle, H5P ve Scratch.
- **Etkinlik dosyaları:** GeoGebra, Desmos, Colab ve Excalidraw.
- **"Hangi ücretsiz aracı kullanayım?"** diye sorabilirsiniz; NogAi 33 araçlık rehberden önerir. Ücret sınırları değişebilir, kesin bilgi aracın kendi sitesindedir.

NogAi bu sitelere dosyayı kendiliğinden yüklemez.

## Neler kaldırıldı ve neden

Yapay zekâ servisleri web sitelerinin programla kullanılmasına izin vermiyor, hesap kısıtlanabiliyor. Skill'ler silinmedi, resmi yola geçirildi.

| Kaldırılan | Yerine |
|---|---|
| Gemini sitesini açıp yanıtı alma, Chrome eklentisi | Gemini API anahtarı veya Antigravity CLI |
| Görsel istemini ChatGPT, Gemini veya Midjourney sitesinde açma | Codex programı (aboneliğinizle) veya OpenAI API |
| Tarayıcı ve masaüstü kontrolüyle yapay zekâ siteleri | API anahtarı veya komut programı |
| Google Akademik'te otomatik arama | Sayfa açılır, aramayı siz yaparsınız. OpenAlex, Crossref ve diğer veritabanları otomatik aranır |

Midjourney'nin herkese açık resmi API'si yok, bu yüzden uygulamada da yok. NotebookLM'in (yeni adı Gemini Notebook) resmi API'si Kasım 2026'da önizlemeye açıldı, ama yalnızca not defteri açıp kaynak ekliyor; ses veya video ürettirmiyor. NogAi Studio'ya eklenmedi.

## Resimlerden video

Sohbete "`fotograflar` klasöründeki resimlerden video yap" yazın. Ayrıntıları aynı cümlede verebilirsiniz; hazır cümleler boş sohbetteki **Örnekler** düğmesinde.

- **Geçişler:** rastgele, tek bir efekt veya bir tür (yumuşak, kayan, şekilli, hareketli). Geçiş süresini ve resmin ekranda kalma süresini saniye olarak yazın.
- **Yazı:** başa başlık, resimlerin üzerine açıklama, geçişlerin üzerine yazı eklenir.
- **Şablon:** "bunun şablonunu da üret" derseniz ayarlar dosyaya kaydedilir. Sonra "bu şablonla şu klasörden video yap" demeniz yeter.
- **Müzik:** kendi ses dosyanızı verin. İnternetten bulunan fotoğraf ve müzikte kullanım hakkına bakın; lisans bilgisi kaynak listesine yazılır.

## Tariften çalışan proje

"Öğrenci ve ders kaydı tutan bir site yap, Django olsun" gibi yazmanız yeterlidir. Blazor, Django ve FastAPI'de veritabanı, yönetim paneli ve sayfalar birlikte kurulur, site açılıp denenir. Razor, Flask, Express ve düz HTML şablonları da vardır; başka dillerde ajan projeyi yazar, hazırlık ve başlatma komutlarını onayınızla çalıştırır. .NET projeleri .NET SDK, Express ise Node.js ister.

Yönetici parolası sohbete yazılmaz, projedeki `veri/yonetici-parolasi.txt` dosyasındadır. Sonradan alan eklerken veritabanı önce yedeklenir.

## Python araçları, podcast ve anlatım videosu

`python-araclari` skill'inde 556 hazır Python aracı vardır: video, ses, resim, 3B, belge, veri, web, eğitim. Ajan uygun aracı bulup çalıştırır, sıfırdan kod yazmaz. Ek kütüphane gerekiyorsa onayınızla kurar; `torch` ve Blender isteyenler büyük indirmedir. Ekran, kamera, ileti gönderme, komut ve silme araçları her seferinde sorar. Pencere açan beş araç bu Python sürümünde çalışmaz.

- "Bu makaleden iki kişilik podcast yap": metin, MP3, altyazı, istenirse video.
- "Bu belgeden anlatım videosu hazırla": seslendirilmiş slaytlı MP4.
- "Bu dosyayı sesli oku": tek sesle MP3.

Ses, Evren'in ses modelinden gelir; Evren anahtarı yoksa Windows'un Türkçe sesi kullanılır.

## Turbo modu

Mesaj kutusundaki **Turbo** düğmesi açıkken ajan, proje klasöründe dosya değiştirme, komut çalıştırma ve açık skill'leri tek tek sormaz. Proje klasöründe adı açıkça yazılan dosya ve klasörü silme de sorulmaz, çünkü önce yedeğe alınır.

Yine sorulur: yedeği alınamayan veya toplu silme, klasör dışı, internete gönderme ve yayımlama, ücretli servis, sistem değişikliği, ekranı kullanma, tarayıcı ajanı, tarayıcıda ilk kez işlem yapılan site, tanınmayan eklenti. Bir siteye istek gönderen veya klasör dışındaki tek bir klasörü kullanan komutta **Bu sohbette … için hep izin ver** düğmesi çıkar; izin yalnızca o site veya klasör için, o sohbette ve Turbo açıkken geçerlidir. Silme, yayımlama, ücretli servis ve sistem değişikliği bu izne girmez.

İş sürerken de açılabilir: bekleyen onay kendiliğinden geçer. Plan onayı da beklenmez.

Her turdan önce klasörün yedeği alınır (dosya başına 50 MB, toplam 500 MB, en çok 8000 dosya; `node_modules` gibi yeniden üretilebilen klasörler hariç; bunlar silinirse geri gelmez). Tur bitince değişen dosyalar listelenir, **Hepsini geri al** eski hâline döndürür. Son on turun yedeği saklanır.

Komut denetimi bilinen riskleri yakalar, tam koruma değildir: ajanın yazıp çalıştırdığı bir program sizin yetkinizle çalışır ve klasör dışındaki etkisi geri alınamaz.

## Çalışma raporu (debug.md)

Her çalışmanın sonundaki **debug.md indir** bağlantısı raporu kaydeder: yapılan işler, yapılamayanlar ve nedeni, hatalar, her adımın süresi, en uzun süren adımlar, kullanılan model ve sürüm. Son 50 rapor bu bilgisayarda durur, hiçbir yere gönderilmez. İsteğin metni, yanıtlar, belge içerikleri ve anahtarlar yazılmaz; dosya adları, plan başlıkları ve hata iletileri yazılır. Paylaşmadan önce bir göz atın. **Ayarlar > Ajan ve görünüm** bölümünden kapatılır, son 20 çalışma tek dosyada indirilir.

## Akademik veritabanları

| Erişim | Veritabanları |
|---|---|
| Anahtarsız | OpenAlex, Crossref, Semantic Scholar, TR Dizin, PubMed, arXiv, ERIC, DOAJ, Europe PMC, OpenAIRE, HAL, Çin yayınları (OpenAlex üzerinden) |
| API anahtarıyla | Scopus, Web of Science, IEEE Xplore, Springer Nature, CORE |
| Yalnızca dolaylı | DergiPark (anahtar kelimeyle arama API'si yok; dergileri TR Dizin, Crossref, DOAJ ve OpenAlex'te taranır) |
| Resmi açık API yok | YÖK Ulusal Tez Merkezi, CNKI |

Anahtar **Ayarlar > Skill'ler > Akademik arama** bölümüne girilince o veritabanı aramalara kendiliğinden katılır. Tam metin kendi tarayıcınızda açılır; üniversite ağındaysanız yayıncı kurumunuzu IP adresinden tanır. Kampüs dışı için kütüphane vekil adresi girilebilir.

### Başka veritabanı eklemek

JSON döndüren her arama adresi (ör. kurumunuzun sözleşmesi olan Wanfang) **Ek veritabanları** ayarına yazılabilir:

```json
[{"ad": "Örnek", "adres": "https://api.ornek.org/ara?q={sorgu}&n={adet}&bas={yil_bas}&son={yil_son}",
  "basliklar": {"X-Key": "anahtarınız"}, "liste": "sonuc.kayitlar",
  "alanlar": {"baslik": "title", "yazarlar": "authors.name", "yil": "year", "dergi": "journal", "doi": "doi", "oz": "abstract", "atif": "citations", "url": "link"}}]
```

`liste` kayıt dizisinin, `alanlar` her kayıttaki değerlerin yoludur.

## GitHub ve depolar

**Ayarlar > GitHub ve depolar** bölümünden hesabınızı bir kez bağlayın: **Anahtar al** deyin, açılan GitHub sayfasında anahtarı oluşturup yapıştırın. GitLab, Codeberg/Gitea ve kullanıcı adı ile anahtar kabul eden başka Git sunucuları da bağlanır. Anahtar bu bilgisayarın kasasında durur; modele, sohbete veya klasördeki dosyalara yazılmaz.

- **Gönderme:** "bu klasörü kullanici/depo deposuna gönder" yazın. Depo yoksa özel olarak açılır. Klasör o depoya bağlanır, sonra yalnızca "gönder" yazmanız yeter.
- **İndirme:** "kullanici/depo deposunu indir" yazın. Herkese açık depolar için hesap gerekmez. Aynı depo yeniden istenirse klasör güncellenir.
- **Onay:** gönderilecek dosyalar, depo ve herkese açık olup olmadığı bir kartta gösterilir; Turbo açıkken de sorulur. Bir klasörü ayarlardan deposuyla eşleştirip **Sormadan gönder** kutusunu işaretlerseniz kart çıkmaz.
- **Gönderilmeyenler:** `.env`, özel anahtar dosyaları, `node_modules`, `.venv` ve benzerleri. Dosyalarda anahtara benzeyen metin bulunursa her durumda sorulur. Bu denetim bilinen biçimleri yakalar, her şifreyi tanımaz.
- Depodaki değişikliklerin üzerine zorla yazılmaz. Aynı yer iki tarafta da değişmişse gönderim durur ve hangisinin kalacağı sorulur. 100 MB'tan büyük dosya gönderilmez.
- Bilgisayarda Git yoksa taşınabilir sürümü (yaklaşık 45-65 MB) onayınızla iner.

## Güncelleme

Uygulama ve skill'ler [github.com/purkusur-pixel/NogAi](https://github.com/purkusur-pixel/NogAi) deposundan güncellenir. Açılışta ve altı saatte bir bakılır.

- **Uygulama:** Releases sayfasında yeni sürüm varsa solda **Güncelleme al** çıkar. Onaylayınca bilgisayarınıza uygun dosya iner. SHA-256 özeti GitHub'daki kayıtla aynı değilse kurulum başlamaz.
- **Skill'ler:** yeni veya güncel skill varsa haber verilir. **Ayarlar > Skill'ler > GitHub'daki skill'ler** listesinden tek tek veya **Hepsini güncelle** ile kurarsınız. Yeni skill kapalı gelir, inceleyip açarsınız. Güncellenen hazır skill'in sayfasından uygulamayla gelen sürüme dönebilirsiniz.

Başka bir kaynak kullanmak için **Ayarlar > Ajan ve görünüm > Güncelleme kaynağı** alanına `kullanici/depo` yazın. Hazır skill'ler yalnızca uygulamanın kendi deposundan güncellenir.

Sürüm yayımlamak için `v1.19.1` biçiminde etiketli bir sürüm açıp şu dosyaları ekleyin; adları değiştirmeyin:

| Sistem | Dosya | Güncelleme nasıl kurulur |
|---|---|---|
| Windows | `NogAiStudio-Kurulum-1.19.1.exe` | Kurulum açılır |
| Ubuntu, Debian | `NogAiStudio-1.19.1-linux-x64.deb` | Yönetici parolası sorulur, uygulama yeniden açılır |
| Mac (Apple silikon) | `NogAiStudio-1.19.1-mac-arm64.dmg` | Uygulama değiştirilir ve yeniden açılır |
| Mac (Intel) | `NogAiStudio-1.19.1-mac-x64.dmg` | Aynı |

Depo özel ise yalnızca o depoya erişimi olan GitHub hesabını bağlamış kişiler güncelleme alır. 1.14.1 ve öncesi yalnızca depodaki `katalog.json` dosyasına bakar; `depo-sablonu/` içindeki iş bu dosyayı sürüm yayımlanınca kendiliğinden yazar. Varsayılan kaynak `extension/lib/site.js` içindeki `VARSAYILAN_KAYNAK` değeridir.

## Skill eklemek

**Ayarlar > Skill'ler > Skill ekle**

| Yol | Ne olur |
|---|---|
| Python kodumu dönüştür | `.py` dosyanız çalıştırılmadan okunur, fonksiyonları araca çevrilir. Koda yazılmış anahtarlar kopyadan çıkarılır ve ayara dönüşür. |
| Paketten ekle | Size gönderilen `.evrenskill` veya `.zip`. Dosyaya çift tıklamak da yeterli. |
| Klasörden ekle | `SKILL.md` bulunan klasör. |
| İnternetten ekle | GitHub deposu, depo içindeki klasör veya paket adresi. |
| Boş skill başlat | Örnek dosyalarla yeni skill. |

**GitHub'daki skill'ler** düğmesi depodaki paketleri gösterir; oradan kurulur ve güncellenir. Kendi deponuzu açmak için kaynak koddaki `depo-sablonu/` klasörünü kullanın.

Dağıtmak için skill sayfasındaki **Paketle ve paylaş** düğmesi `.evrenskill` dosyası üretir. Girdiğiniz anahtarlar pakete girmez. Dışarıdan gelen skill kapalı gelir; dosyaları ve riskli işlemleri gösterilir, siz açarsınız.

### İsteğe bağlı skill: anlamsal arama

**Ayarlar > Skill'ler** sayfasında işaretsiz kutu olarak gelir; işaretlenince ONNX Runtime ve EmbeddingGemma modeli (toplam yaklaşık 270 MB) iner. Model `%LOCALAPPDATA%\EvrenStudio\anlamsal-arama` klasöründe durur (Linux ve Mac: `~/.cache/evren-studio/anlamsal-arama`). Modelin lisansı [Gemma Kullanım Koşulları](https://ai.google.dev/gemma/terms)'dır, NogAi Studio ile dağıtılmaz.

Kendi skill'inizi böyle yapmak için `skill.json` içine `"istegeBagli": true` ve `"kurulum": {"dosya", "hazirla", "kaldir", "ne", "nasil", "boyut", "gizlilik"}` yazın. `hazirla` ve `kaldir`, dosyadaki fonksiyon adlarıdır.

### İsteğe bağlı skill'ler: tarayıcı ajanı, HTML'den video, uygulama inceleme

Üçü de **Ayarlar > Skill'ler** sayfasında işaretsiz gelir; işaretlenmeden bir şey inmez. HTML'den video ve uygulama inceleme için Node.js (nodejs.org, özeti doğrulanır) ve npm paketleri `%LOCALAPPDATA%\EvrenStudio\node` klasörüne iner (Linux ve Mac: `~/.cache/evren-studio/node`). Sürümler her skill'in `kilit/package-lock.json` dosyasında sabittir, npm kurulum betikleri çalıştırılmaz. Bilgisayarınızdaki Node.js kurulumuna dokunulmaz.

### Hazır gelen açık kaynak skill'ler

Site deneme, arayüz denetimi, güvenlik sağlamlaştırma, sistemli hata ayıklama, önce test, kod inceleme, MCP sunucusu yazma, plan sınama, iş devretme, konu öğretme, tema, afiş, üretken desen, sürüm notu, toplantı analizi, dosya düzenleme, özgeçmiş uyarlama, çekiliş, kurum içi yazı, uzun görev planı ve GitHub okuma. Türkçeye uyarlandılar; kaynakları ve lisansları her skill klasöründeki `LISANSLAR.md` dosyasındadır.

### Dosya düzeni

```
skill-adi/
  SKILL.md      name, description ve modele yönerge
  skill.json    başlık, sürüm, kütüphaneler, ayarlar, araçlar
  scripts/*.py
```

`skill.json` içine örnek istemler koyabilirsiniz. Boş sohbet ekranındaki **Örnekler** düğmesinde kategorilerine göre görünür; tıklanınca yazı kutusuna gelir, gönderilmez. `[köşeli parantez]` içindekileri kullanıcı doldurur. En çok 40 örnek, istek başına 4000 karakter.

```json
"ornekler": [{"kategori": "Klasörden video", "baslik": "Kısa albüm", "istek": "[klasör yolu] içindeki fotoğraflardan video yap."}]
```

Kod içinde `from evren_sdk import ayar, girdi_yolu, cikti_yolu, llm, ocr, ses_yaz, ses_oku, sirala, svg_png, turbo` kullanılabilir.

## Makine öğrenmesi

Sohbete yazmanız yeterlidir: "Bu tablodan mezuniyet notunu tahmin eden model kur". Ajan veriyi inceler, hazır eğitim betiğini başlatır; ilerleme ve süre sohbette görünür. Tablo, zaman serisi, metin, resim, kümeleme ve anomali işleri vardır. Sonuçlar ve betiğin kopyası `ciktilar/makine-ogrenmesi` klasörüne yazılır; eğitim verisinin kopyası da orada durur, kişisel veri varsa klasörü paylaşmadan silin. Derin öğrenme için PyTorch ilk kullanımda sorularak iner.

## Belgelerinizin görünümüyle rapor ve sunum

"Bu sonuçlardan kılavuz şablonuyla rapor hazırla" veya "proje şablonuyla 10 slaytlık sunu yap" yazın. Rapor şablonları: kılavuz, literatür, değerlendirme, özet. Sunu şablonları: proje, olay. Model yalnızca içeriği yazar, dosyayı Python üretir.

## Veritabanı sunucuları

**Araçlar > Veri analizi > Sunucuya bağlan** ile SQL Server, MySQL/MariaDB ve PostgreSQL veritabanlarına bağlanılır. Yalnızca okuma yapılır. Parola güvenli kasada durur, modele gönderilmez. Sorgu sonuçları ise analiz için seçtiğiniz modele gider. SQL Server'da ilk bağlantıda Microsoft'un sürücüsü onayınızla indirilir.

## Belgeler (RAG)

**Ayarlar > Belgeler** bölümünde üç seçenek vardır: basit arama (kurulumsuz), RAG-Anything, kapalı. RAG-Anything kurulumla birlikte gelir; seçince yalnızca bir gömme modeli belirtirsiniz. Yeni sürümü çıkınca **Güncelle** düğmesi görünür. Belge ayrıştırıcısı MinerU, kendi modellerini ilk belgede internetten indirir.

## Dosyaların yeri

- Ayarlar, skill'ler, sohbetler: `%APPDATA%\NogAi Studio\User\globalStorage\evren.evren-ajan`. Daha önce Evren Studio kullandıysanız `NogAi Studio` yerine `Evren Studio` klasörü kullanılmaya devam eder.
- Skill kütüphaneleri ve güncellenmiş RAG-Anything: `%LOCALAPPDATA%\EvrenStudio`
- Linux: `~/.config/NogAi Studio`, Mac: `~/Library/Application Support/NogAi Studio` (alt klasörler aynıdır, kütüphaneler de burada durur)

### Linux ve Mac'te farklı olanlar

- Ücretsiz ses: Linux'ta `espeak-ng`, Mac'te sistemin Türkçe sesi. Ücretsiz OCR: `tesseract` (deb paketi ikisini de önerilen paket olarak kurar).
- Tarayıcı işleri için Edge, Chrome, Chromium veya Brave kurulu olmalıdır; Firefox ve Safari ile çalışmaz.
- Word ve PowerPoint'ten PDF'e çevirme Microsoft Office yerine LibreOffice ile yapılır.
- Yerel görsel üretimi Linux'ta NVIDIA kartla çalışır. Mac'te ve AMD kartlı Linux'ta yalnızca işlemciyle çalışır, çok yavaştır; API önerilir.
- Intel Mac'te RAG-Anything yoktur (PyTorch bu işlemciler için artık yayımlanmıyor); basit arama kullanılır.
- Mac'te fare ve klavye kontrolü ilk kullanımda Erişilebilirlik ve Ekran Kaydı izni ister.

## Kaynaktan derlemek

- `extension/`: ajan, ayar ekranı, skill'ler (derleme adımı yok, düz JavaScript ve Python)
- `paket/derle.py`: VSCodium'un `win32-x64` zip'i, Microsoft'un Türkçe dil paketi (`vscode-loc`), NuGet `python` 3.13 paketi ve `win_amd64` tekerleriyle uygulama klasörünü üretir. Seçenekleri dosyanın başında yazar.
- `paket/win_paket.py`: Windows kurulum dosyası (`kurulum.nsi`, `makensis`). `--kucuk <önceki derleme klasörü>` ile yalnızca değişen dosyaları taşıyan `NogAiStudio-Guncelleme-<en eski>-<yeni>.exe` de çıkar; Releases'a tam kurulumla birlikte yüklenirse 1.19.2 ve sonrası onu indirir. `paket/deb_yap.py`: Ubuntu/Debian paketi. `paket/mac_yap.py`: Mac paketi (`rcodesign` ile ad-hoc imza).
- Linux ve Mac için `derle.py`'ye VSCodium'un `linux-x64`, `darwin-arm64` veya `darwin-x64` paketi, python-build-standalone'un `install_only_stripped` Python 3.13'ü ve o platformun tekerleri verilir.
- `test/birim.js`: birim denemeleri. `test/depo.js`: depoya gönderme, indirme ve sürüm bulma. `test/sahte_api.py`: gerçek anahtar istemeyen deneme sunucusu.

## Lisanslar

Birlikte gelen Python kütüphanelerinin lisansları `python\Lib\site-packages\*.dist-info` ve `rag\Lib\site-packages\*.dist-info` klasörlerindedir. `lameenc` LGPL lisanslı LAME kodunu, RAG-Anything ise MinerU'yu içerir; MinerU'nun lisansı Apache 2.0'a ek koşullar taşır ve MinerU ile çevrimiçi hizmet sunulursa adının belirtilmesini ister. SQL Server sürücüsü Microsoft lisanslıdır ve kurulumda yoktur, ilk bağlantıda sorularak indirilir. psycopg LGPL-3.0 lisanslıdır. Video skill'inin kullandığı FFmpeg (GPL) kurulumda yoktur, ilk kullanımda sorularak indirilir. PDF araçları MIT lisanslı pdf-sunucu projesinden uyarlanan bölümler içerir (`pdf-araclari/LISANSLAR.md`). Matematik skill'i D3, Three.js, Acorn ve Viz.js (Graphviz, EPL-2.0) içerir (`matematik-grafik/LISANSLAR.md`). 13 açık kaynak skill Apache 2.0 ve MIT lisanslıdır, `canvas-design` yazı tipleri SIL OFL 1.1 lisanslıdır; dağıtırken `LICENSE.txt`, `LISANSLAR.md` ve `*-OFL.txt` dosyalarını silmeyin.
