# Yerel ve API ile çalışma kılavuzu

İki ayrı seçim vardır ve ikisi de isteğe bağlıdır: **görsel modeli** (resim üretir) ve **sohbet modeli** (yazar, kod yazar, dosyalarınızla çalışır). Birini yerelde, diğerini API ile kullanabilirsiniz.

## Görsel modeli

**Ayarlar > Görsel modeli** sayfasının üstünden seçin. Sohbette "şunun görselini yap" dediğinizde de bu seçim geçerlidir.

| | API (internette) | Yerel (bu bilgisayarda) |
|---|---|---|
| Ücret | Servise göre görsel başına; Cloudflare'in günlük ücretsiz kotası vardır | Ücretsiz |
| Gereken | Servisin anahtarı | 8 GB ve üzeri ekran kartı, 15-20 GB disk |
| İstem ve görselleriniz | Seçtiğiniz servise gider | Bilgisayarınızda kalır |
| Kendi modelini eğitme | Yok | Var (12 GB ekran kartı önerilir) |
| Modeller | FLUX, OpenAI, Google, Hugging Face | FLUX.2 klein, SDXL |

**API ile:** **API** seçin, servisi seçip anahtarını kaydedin, ne çizileceğini yazıp **Ücreti göster ve üret** deyin. Ücret ve gidecek içerik onayınıza gelir; onaylamadan istek gitmez.

**Yerelde:** **Yerel** seçin, FLUX.2 klein yanındaki **Kur ve indir** düğmesine basın. ComfyUI ve model kurulur; Ollama gerekmez. Sonra **Üret** sekmesinde yazıp **Üret** deyin. Uygun ekran kartı yoksa çalışır ama çok yavaştır. **Adım** kutusunu boş bırakın; FLUX.2 klein için doğru değer 4'tür.

## Ölçüyü kendiniz belirleme

**En × boy (piksel)** kutularına istediğiniz ölçüyü yazın: 230 × 500, 4000 × 200 veya 16 ile 8192 arasında başka bir ölçü. Dosya tam o ölçüde kaydedilir. API ve Yerel sayfalarında aynıdır.

- **Biçim** listesindeki hazır oranlar kısayoldur, kullanmak zorunda değilsiniz. Sık kullandığınız ölçüye ad verip **Listeye ekle** deyin.
- Bir görsel eklediyseniz **Fotoğrafla aynı** onun ölçüsünü birebir alır.
- **Yerelde** FLUX.2 klein yazdığınız oranda çizer. SDXL çok uzun ölçülerde kenarlardan keser.
- **API'de** bazı servisler her oranı çizemez. Kutunun altında servisin hangi oranda çizeceği ve kenarlardan ne kadar kesileceği yazar. **Alanı doldur, taşanı kes** yerine **Tamamı görünsün, boşluğu doldur** seçerseniz hiçbir yer kesilmez. Servisin gönderdiği ilk dosya da klasörde kalır.
- Çok büyük ölçülerde görsel daha küçük çizilip büyütülür; ayrıntı artmaz.
- **Kaç görsel** ve **Çeşit** listelerinde **Elle gir** ile sayıyı da yazabilirsiniz. API'de bir seferde en çok 40 görsel üretilir.

## Bir kez yazıp çok çeşit üretme

İstemi bir kez yazarsınız, NogAi Studio her çeşidi sırayla üretir. Üretim sürerken **Ne çizilsin?** kutusu o an çizilen çeşidi gösterir, bitince kendi yazdığınız metin geri gelir. Bu sırada başka sayfada çalışabilirsiniz. API ve Yerel seçiminde aynı şekilde çalışır.

**1. yol, çeşitleri siz veya model yazar:** **Çeşit** kutusundan sayıyı seçin. Açılan **Çeşitler** kutusuna her satıra bir tane yazın (sarı kedi, siyah kedi, benekli siyah kedi). Boş bıraktıklarınızı Ek işler'deki model yazar.

**2. yol, şablon dosyası:** model gerekmez, istemleri Python hazırlar.

1. **Çeşitleri şablon dosyasından al** kutusunu işaretleyin.
2. **Örnek: çeşitler** veya **Örnek: duygular** düğmesine basıp dosyayı bir klasöre kaydedin. Dosya düzenlemeniz için açılır.
3. Listeleri değiştirip dosyayı kaydedin. Örnek dosyanın özü şudur:

```
istem: {konu}, {renk} renkli, {duruş}, düz beyaz arka plan
renk: sarı | siyah | benekli siyah
duruş: oturuyor | koşuyor
birleştir: hepsi
```

4. **Ne çizilsin?** kutusuna konuyu yazın (sevimli bir kedi). Bu metin `{konu}` yerine gelir.
5. **İstemleri göster** ile sonucu görün, sonra üretin. Bu örnekten 3 renk ve 2 duruş için 6 görsel çıkar.

`birleştir: hepsi` her rengi her duruşla eşler. `birleştir: sırayla` birinci rengi birinci duruşla, ikinciyi ikinciyle eşler; duygu örneği bunu kullanır.

**Aynı karakterin duyguları:** karakterin görselini **Görsel ekle** ile ekleyin, duygu örneğini seçin, konuya karakteri kısaca yazın.

**API ile ücret:** bütün çeşitlerin toplam ücreti üretimden önce tek kartta gösterilir. **Tek işte en çok harcama** sınırınız bu toplama uygulanır. Tek seferde en çok 20 çeşit gönderilir.

**Bir çeşit üretilemezse:** sıradakine geçilir ve hangisinin neden olmadığı sonuçların üstünde yazar. Arka arkaya ikisi olmazsa üretim durur.

## Şablon, sonuç ve eğitim

**Asset şablonu:** şablon görsellerinizi ekleyip **Asset şablonu olarak böl** deyin. Yanlış ayrılan yerleri ızgarayla veya görselin üzerinde sürükleyerek düzeltin. Her bölge için aynı ölçüde yeni görsel üretilir.

**Hazır sayfayı parçalara ayırma:** şablonu böldükten sonra **Bölgeleri olduğu gibi ayrı PNG kaydet** deyin. **Arka planı saydam yap** işaretliyse arka plan silinir.

**Üretilen görselle devam etme:** görsele sağ tıklayın; kaydedebilir, referans yapabilir, büyütebilir veya ayarlarını yeniden kullanabilirsiniz. Eskileri **Önceki görseller** bölümünde bulursunuz.

**Kaç görselle ne yapmalı:** 1-4 görseli doğrudan ekleyin, eğitim gerekmez. 5 ve üzerinde **Bu görsellerle model eğit** düğmesi çıkar; ayarlar sayıya göre hazırlanır. Eğitim için 12 GB ekran kartı belleği önerilir, 8 GB'ta bellek yetmeyebilir.

**Motor açılmazsa:** NogAi Studio en çok 8 dakika bekler, sonra nedeni gösterir. Sohbete "görsel motorunu teşhis et" yazın veya `evren-teshis.bat` dosyasını çalıştırın. Motorun günlüğü `%LOCALAPPDATA%\EvrenStudio\gorsel\motor.log` dosyasındadır.

Türkçe istemi İngilizceye sohbet modeliniz çevirir. Yerel görsel üretirken istemin de dışarı çıkmamasını istiyorsanız sohbet modelini de yerel yapın veya **İstemi İngilizceye çevir** kutusunu kapatıp İngilizce yazın. Sohbet modeli de yereldeyse NogAi Studio ikisini sırayla çalıştırır; ekran kartı belleği yetsin diye biri kapanıp diğeri açılır, bu birkaç saniye sürer.

# Resimlerden video

Boş sohbette **Örnekler** düğmesine basıp video örneklerinden birini seçin, köşeli parantezli yerleri doldurup gönderin. Kendiniz de yazabilirsiniz:

"`[klasör]` klasöründeki resimlerden video yap. Başına `[başlık]` yaz, geçişler rastgele ve 1,5 saniye olsun, resimlerin üzerine dosya adını yaz, bunun şablonunu da üret."

- Geçişte tek efekt veya tür seçilebilir: yumuşak, kayan, şekilli, hareketli.
- Yazı resimlerin de geçişlerin de üzerine konabilir.
- Şablonu bir kez ürettikten sonra "bu şablonla `[klasör]` klasöründen video yap" demeniz yeter.

# Sohbet modeli

NogAi Studio'da yanıtları üreten model iki yerde çalışabilir: internetteki bir serviste (API) veya kendi bilgisayarınızda (yerel). İkisini de hazırlayıp mesaj kutusundaki **API / Yerel** seçimiyle istediğiniz an geçiş yapabilirsiniz. Sohbetleriniz, dosyalarınız ve skill'leriniz iki kipte de aynıdır.

## Hangisini seçmeliyim?

| | API (internette) | Yerel (bu bilgisayarda) |
|---|---|---|
| Ücret | Servisin hesabınıza tanıdığı kota veya ücret | Ücretsiz; elektrik ve disk harcar |
| İnternet | Gerekir | Model indikten sonra gerekmez |
| Yazdıklarınız ve belgeleriniz | Seçtiğiniz servise gider | Model için bilgisayarınızdan çıkmaz |
| Hız | Bilgisayarınızdan bağımsız | Ekran kartınıza bağlı; kart yoksa yavaş |
| Kalite | Büyük modeller, uzun ve çok adımlı işlerde daha güvenilir | Küçük modeller daha çok hata yapar |
| Hazırlık | Anahtar yapıştırmak | Ollama kurup 2-37 GB model indirmek |

- **API seçin:** makale taraması, uzun belge, çok dosyalı kod gibi büyük işlerde veya bilgisayarınızda ekran kartı yoksa.
- **Yerel seçin:** öğrenci verisi, sınav soruları, yayımlanmamış çalışma gibi dışarı çıkmaması gereken içerikte, internetsiz ortamda veya kota harcamak istemediğinizde.

## Ana model olarak neyi seçebilirim?

Hepsi aynı yere oturur; sohbet, skill'ler, dosyalar ve onaylar değişmez. **Ayarlar > Model ve API** sayfasından istediğiniz an değiştirirsiniz.

| Yol | Seçenekler | Gereken |
|---|---|---|
| API | Evren, OpenAI, Gemini, Claude, DeepSeek, Groq, Mistral, Grok ve diğerleri; **Başka bir API ekle** ile her OpenAI uyumlu adres | Anahtar |
| Komutla çalışan program | Codex, Antigravity CLI (Gemini), GitHub Copilot CLI | Programı kurup kendi hesabınızla girmek |
| Yerel | Ollama, LM Studio | Model indirmek |

**Claude:** NogAi Studio içinde API anahtarıyla çalışır. Claude aboneliğiniz varsa NogAi skill'lerini Claude Desktop'a ekleyin:

1. **Ayarlar > Claude Desktop** sayfasında **Claude Desktop'a ekle** deyin.
2. Claude Desktop'ta açılan pencerede yüklemeyi onaylayın. Pencere gelmezse aynı sayfadaki **Elle ekleme ve kaldırma** adımlarını izleyin.
3. Claude Desktop'ta “NogAi skill'lerimi listele” yazın. NogAi Studio açık olmalıdır.

Dosya değiştirme, komut ve internete gönderme NogAi Studio penceresinde onayınıza gelir. Okunan dosyaların metni Claude Desktop'taki sohbete gider.

**Evren anahtarı olmadan:** ana model başka bir seçenekse Evren anahtarı gerekmez. Yazı okuma, ses ve çeviri gibi yan işleri **Ek işler > Sağlayıcı** bölümünden anahtarı olan başka bir servise bağlayın.

**Web siteleri kullanılmaz:** ChatGPT, Gemini, Midjourney gibi siteler programla açılmaz; servislerin koşulları izin vermiyor. Ayrıntı **Güncelleme notları** sayfasında.

## API ile kurulum

1. **Ayarlar > Model ve API** sayfasında **API (internette)** seçin.
2. Servisi seçin (Evren, OpenAI, Gemini ve diğerleri), anahtarınızı yapıştırıp **Kaydet** deyin.
3. Evren kullanıyorsanız **Kullanım şartlarını oku** ile şartları okuyup onaylayın.
4. **Listeyi getir** ile modelleri alın, **Bağlantıyı dene** ile deneyin.

Anahtar bilgisayarınızın şifreli kasasında durur. Başkasına verdiğiniz dosya, skill veya raporlara girmez.

### OmniRoute ile birden çok anahtar

[OmniRoute](https://github.com/cheaper-inference/OmniRoute) birden çok sağlayıcıyı tek adreste toplayan ayrı bir programdır; NogAi ile gelmez. Yaklaşık 3 GB yer kaplar, Node.js 22.22 veya 24 ister.

1. Terminalde `npm install -g omniroute`, sonra `omniroute` yazın. Pencere açık kalsın.
2. Açılan panelde (`localhost:20128`) sağlayıcılarınızı **API anahtarıyla** bağlayın.
3. NogAi'de **Ayarlar > Model ve API > OmniRoute** seçip **Listeyi getir** deyin.

NogAi, OmniRoute'un anahtarsız, çerezli ve sohbet aboneliği kullanan yollarını listeye almaz. Bunlar yazdıklarınızı tanımadığınız sunuculara gönderebilir veya hesabınızı kapattırabilir. OmniRoute bilgisayarınızda çalışsa da istekler internete gider; bu yüzden yerel sayılmaz.

## Yerel kurulum

1. [Ollama](https://ollama.com/download) programını indirip kurun. Windows 10 22H2 veya üstü ister, yönetici yetkisi gerekmez. NVIDIA kartta sürücü 551.61 veya üstü olmalıdır.
2. NogAi Studio'da **Ayarlar > Model ve API** sayfasını açıp **Yerel (bu bilgisayarda)** seçin. Ollama görünmüyorsa Başlat menüsünden açıp **Yeniden denetle** deyin.
3. **Önerilen modeller** listesinde **Bilgisayarınıza uygun** yazan modeli indirin.
4. İnen modelde **Ana model yap** deyin. NogAi Studio modeli ajan için uzun bağlamla hazırlar; yeniden indirme olmaz.
5. **Dene** düğmesine basın. Modelin araç kullanıp kullanamadığını ve ekran kartında mı, işlemcide mi çalıştığını yazar.

### Hangi model?

| Model | İndirme | Önerilen bellek | Kimin için |
|---|---|---|---|
| bonsai-2:4b | 1,6 GB | 8 GB | Ekran kartsız veya eski bilgisayar, basit işler |
| bonsai-2:9b | 3,2 GB | 12 GB | Orta düzey bilgisayar |
| mimo-v2.6:9b | 6,6-8,7 GB | 16 GB | 8 GB ve üzeri ekran kartı |
| qwen3.8:27b | 18-19 GB | 32 GB | 24 GB ekran kartı |
| qwen4:35b | 37 GB | 64 GB | İş istasyonu |

Boyutlar Aralık 2026'da ollama.com'dan alındı. Bellek değerleri yaklaşık önerimizdir. Modellerin Türkçe başarısı ölçülmedi; önemli işte sonucu kendiniz denetleyin.

### Bağlam uzunluğu

Bağlam, modelin bir seferde görebildiği metindir. Ollama, 24 GB'tan az belleği olan ekran kartlarında modeli 4 bin token ile açar. Bu, ajanın yönergesine bile yetmez. Bu nedenle NogAi Studio modeli 16 bin token ile hazırlar. Sığmayan uzun metinler ortasından kısaltılarak modele verilir; tamamı okunsun istiyorsanız belgeyi bölümler hâlinde sorun veya API'ye geçin. Uzun belgelerle çalışacaksanız ve belleğiniz yetiyorsa 32 bin seçin, sonra modelde yeniden **Ana model yap** deyin.

### LM Studio ve benzeri programlar

LM Studio'da modeli en az 16384 bağlamla yükleyip yerel sunucuyu başlatın. Sonra **Yerel** sayfasının altındaki **LM Studio veya başka bir yerel program kullan** bölümünden bağlanın. Olağan adres `http://localhost:1234/v1` biçimindedir. Ollama ve LM Studio dışında OpenAI uyumlu her yerel sunucu da çalışır.

## Yerel kipte ne nereye gider?

| İş | Yerel kipte |
|---|---|
| Sohbet, yazı, kod, dosya düzenleme | Bilgisayarınızda |
| Özet, çeviri, uzayan sohbeti kısaltma | Bilgisayarınızda, aynı modelle |
| Görsel okuma | Modeliniz görsel okuyabiliyorsa bilgisayarınızda |
| Belge arama (basit) | Bilgisayarınızda |
| Anlamsal arama | Bilgisayarınızda; yalnızca modeli bir kez internetten iner |
| RAG-Anything | Ollama'dan bir gömme modeli seçerseniz bilgisayarınızda |
| Ses tanıma, seslendirme, OCR modeli | Kapalı; aşağıdaki izinle API'ye gider |
| Web araması, haber, akademik veritabanı | İnternete bağlanır; arama sözcükleri gider |
| Hugging Face, Cloudflare gibi kendi anahtarını isteyen skill'ler | O servise gider |

**Ek işler internetteki API'yi kullanabilsin** kutusu kapalı gelir. Açarsanız ana model bilgisayarınızda kalır, ses ve OCR gibi işler API'ye gider. İş bölümü de ancak bu izinle çalışır.

Dikkat edilecek iki durum:

- Adı `cloud` ile biten Ollama modelleri internette çalışır. NogAi Studio bunları yerel saymaz ve seçerken uyarır.
- Codex, Antigravity ve Copilot programları bilgisayarınızda kuruludur ama modelleri internettedir. Bu yüzden API tarafında durur.

RAG-Anything için gömme modeli: terminalde `ollama pull qwen3-embedding:0.6b` yazın (639 MB). **Ayarlar > Belgeler** sayfasında sağlayıcı olarak Ollama'yı, model olarak bu adı seçip **Dene** deyin. MinerU, ilk belgede kendi modellerini bir kez internetten indirir.

# Dosyalarınızda anlamsal arama

İsteğe bağlıdır. **Ayarlar > Skill'ler > Anlamsal arama** kutusunu işaretleyin; yaklaşık 270 MB bir kez iner. Kutu işaretli değilken hiçbir şey inmez ve çalışmaz.

- **Ne işe yarar:** soruyla aynı anlama gelen bölümü, sözcükler farklı olsa da bulur. Dosya adını ve sayfa numarasını gösterir.
- **Kullanım:** sohbete dosya ekleyip sorun ya da "[klasör] klasöründeki belgelerde izin süreleriyle ilgili bölümleri bul" yazın. **Belgeler** sayfasına eklediğiniz koleksiyonlar da aranır.
- **İlk arama** dosyaların vektörlerini hesapladığı için bekletir: 100 dolu sayfa, 4 çekirdekli bir denemede yaklaşık 1,5 dakika sürdü. Sonraki aramalarda yalnızca yeni ve değişen dosyalar işlenir.
- **Gizlilik:** vektörler bu bilgisayarda durur. Bulunan bölümler yanıt için sohbet modelinize gider; model de yerelse hiçbir şey dışarı çıkmaz.
- **Okunamayanlar:** taranmış PDF (önce OCR gerekir) ve eski `.doc`, `.ppt`, `.xls` dosyaları.
- **Kapatma ve silme:** işareti kaldırınca kapanır, indirilen model durur. Modeli ve vektörleri silmek için **Ayrıntılar > İndirilenleri sil**. Asıl dosyalarınıza dokunulmaz.

# Tarayıcı ajanı, HTML'den video, uygulama inceleme

Üçü de isteğe bağlıdır. **Ayarlar > Skill'ler** sayfasında kutusunu işaretlemeden bir şey inmez ve çalışmaz.

| Skill | Ne yapar | İnen |
|---|---|---|
| Tarayıcı ajanı | Birkaç siteyi gezip bilgi toplar, karşılaştırır. Boş bir Edge veya Chrome penceresi açar; giriş yapmaz, satın almaz, mesaj göndermez | yaklaşık 35 MB |
| HTML'den video | Hareketli yazılı tanıtım, açıklama ve sosyal medya videosu (mp4, webm, gif) | yaklaşık 140 MB |
| Uygulama inceleme | Bir programı çalıştırmadan inceler: bağlandığı adresler, kütüphaneler, unutulmuş anahtarlar, iki sürümün farkı | yaklaşık 100 MB |

- **Tarayıcı ajanı** her kullanımda onay ister. Sohbet modelinizin yazdığı kodu bilgisayarınızda çalıştırdığı için güvendiğiniz bir model seçin ve gezilecek siteleri yazın.
- **Uygulama inceleme** yalnızca kendi yazdığınız veya incelemeye hakkınız olan programlar içindir.

# Kod haritası

NogAi, yazılım projesi olan bir klasörde (en az 8 kod dosyası) kod haritasını bütün sohbetlerde kendiliğinden kullanır. Bir işlevi değiştirmeden önce nereden çağrıldığına bakar.

- **İlk kullanım:** Python kütüphanesi için bir kez onay sorulur, yaklaşık 30 MB iner.
- **Kendiniz sormak için:** "[işlev adı] değişirse nereler etkilenir?" veya "bu projenin kod haritasını tarayıcıda açılacak biçimde çıkar" yazın.
- **Gizlilik:** harita bu bilgisayarda çıkarılır ve durur. Bulunan satırlar yanıt için sohbet modelinize gider.
- **Sınır:** kodu çalıştırmadan okuduğu için bazı çağrıları göremez; adın geçtiği öteki satırları da ayrıca listeler.
- **Kapatmak:** **Ayarlar > Skill'ler > Kod haritası** anahtarı. Saklanan haritaları silmek için "kod haritalarını sil" yazın.

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| Bilgisayarınızdaki model programına ulaşılamadı | Ollama'yı Başlat menüsünden açın, yeniden deneyin |
| İlk yanıt çok geç geliyor | Model belleğe yükleniyor. Ollama kullanılmayan modeli 5 dakika sonra bellekten çıkarır |
| Hep yavaş | **Dene** düğmesi işlemcide çalıştığını yazıyorsa daha küçük model veya 12 bin bağlam seçin, ekran kartı sürücüsünü güncelleyin |
| Yanıt veriyor ama dosyalara dokunmuyor | Model araç kullanamıyor. Listede **Araç kullanır** yazan bir model seçin |
| Uzun işte konuyu unutuyor | Bağlamı 32 bin yapın, işi parçalara bölün veya API'ye geçin |
| Bellek yetmedi hatası | Daha kısa bağlam veya daha küçük model seçin, açık programları kapatın |
| Disk doldu | Kullanmadığınız modelleri **Sil** ile kaldırın. Model klasörünü taşımak için Windows'ta `OLLAMA_MODELS` ortam değişkenini ayarlayıp Ollama'yı yeniden açın |
| API anahtarı kabul edilmedi | Anahtarı yeniden yapıştırın; Evren'de kullanım şartlarını onaylayın |
