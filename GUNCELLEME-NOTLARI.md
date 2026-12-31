# Güncelleme notları

Her sürümün yenilikleri, düzeltmeleri ve kaldırılanları burada yazar.

## 1.20.2 (1 Ocak 2027)

### Yeni

- **Antigravity Tam Kontrol MCP Köprüsü (`nogai-kontrol`):** **Ayarlar > Antigravity (MCP)** sayfasından tek tıkla kurulan yerel MCP sunucusu ve `araclar/nogai_kontrol.py` Python SDK'sı ile NogAi Studio artık Antigravity ve dış kodlar tarafından tamamen kontrol edilebilir: sohbet/ajan yönetimi, onay ve Turbo kontrolü, 55+ skill çalıştırma ve yeni Python skill'i oluşturma, model/API ayarları, proje yönetimi, artımlı güncelleme ve canlı JavaScript/VS Code API çalıştırma (`nogai_kod_calistir`).
- **Çevrimdışı kontrol ve soğuk başlatma:** NogAi Studio kapalıyken bile MCP araçları kayıtlı sohbetleri, ayarları ve skill'leri yönetir; canlı görev çağrıldığında NogAi Studio'yu otomatik başlatır ve 127.0.0.1 üzerinde 256-bit tek kullanımlık Bearer belirteciyle bağlanır.

## 1.20.1 (1 Ocak 2027)

### Yeni

- **Telefonda satır içi resim, video ve ses önizleme:** Ajanın ürettiği görseller, videolar ve ses dosyaları 256-bit P2P üzerinden doğrudan telefon sohbet ekranında önizlenir ve indirilebilir.
- **Telefondan her türlü dosya yükleme:** Sohbet altındaki **📎 Dosya Ekle** veya Dosyalar çekmesindeki **⬆ Yükle** ile `.zip`, `.rar`, resim, video, PDF ve her türlü dosya 256-bit şifreli P2P üzerinden PC'deki proje klasörüne aktarılıp ajana eklenebilir.
- **Tam ekran mobil PWA:** Eşli telefon modunda üst web sitesi çubuğu gizlenerek tam ekran uygulama alanı sağlanır.

## 1.20.0 (31 Aralık 2026)

### Yeni

- **256-Bit Sıfır-Sızıntılı P2P Telefon Senkronizasyonu ve Karekod Eşleştirme.** **Ayarlar > Telefon (P2P)** sayfasından karekod oluşturup `nogai.com.tr` PWA sayfasından okutarak telefonunuzu bilgisayarınıza bağlayabilirsiniz. 256-bit anahtar yalnızca PC işletim sistemi kasasında ve telefonunuzda durur; sunucuya asla gönderilmez. P2P açıldığı saniye sunucu devreden çıkar; katı Simetrik CGNAT ağları için isteğe bağlı 256-bit şifreli köprü yedeği bulunur.
- **Üst çubukta telefon kontrolü güvenlik bildirimi.** Bilgisayarınızda eşli bir telefon varsa üst başlık çubuğunda her zaman kırmızı güvenlik bildirimi ("Bu NogAi telefon tarafından da kontrol ediliyor") görünür. Kendi eşleşmeniz değilse tek tıkla **Bağlantıyı Kopar** diyerek anahtarı silebilir ve erişimi anında kesebilirsiniz.
- **Dosya bazlı artımlı güncelleme.** NogAi Studio içinden **Güncelleme al** dediğinizde artık tüm proje/kurulum silinip yeniden yüklenmez; yalnızca SHA-256 özeti değişen veya yeni eklenen dosyalar yerinde güncellenir ve pencere saniyeler içinde yenilenir.

## 1.19.4 (31 Aralık 2026)

### Düzeltilen

- **Program içinden küçük güncelleme "Kurulu dosyalar bu küçük güncellemeye uymuyor" diyerek duruyordu.** Program ilk açılışta kendi önbellek dosyalarını yeniden yazıyor, güncelleme de bunları bozulmuş dosya sanıyordu. Artık önbellek denetlenmez; güncelleme 1 MB kadar iner ve yalnızca değişen dosyaları yazar.
- Küçük güncelleme bir kez uymazsa yalnızca o sürüm tam paketle kurulur, sonraki sürümde yine küçük güncelleme denenir.

### Değişen

- Güncelleme ekranı dosyaları tek tek sıralamak yerine ne yaptığını yazar: karşılaştırma, değişen dosyaları yazma, denetleme, yerine koyma. Sorun çıkarsa hangi dosyadan kaynaklandığını gösterir.

## 1.19.3 (31 Aralık 2026)

### Düzeltilen

- **Açık klasördeki grafik ve dosyaların önizlemesi "Bu dosya açık klasörün dışında." diyerek açılmıyordu.** Windows'ta sürücü harfinin büyük veya küçük yazılması (`C:` ile `c:`) aynı dosyayı farklı gösteriyordu. Skill'lerin ürettiği dosyalar, veri analizi grafikleri ve "Yanda aç ve düzenle" düğmesi artık çalışır.
- Aynı düzeltme eşlenmiş ağ sürücüsünden veya klasör bağlantısından açılan klasörlerde de geçerlidir. Açık klasörün dışındaki dosyalar yine açılmaz.

## 1.19.2 (31 Aralık 2026)

### Düzeltilen

- **Windows'ta güncelleme "Dosya yazmak için açılırken hata meydana geldi … python.exe" diyerek duruyordu.** Arkada açık kalan bir NogAi süreci dosyayı kilitliyordu. Kurulum artık kendi klasöründen çalışan bu süreçleri kendisi kapatır; bilgisayarınızdaki başka programlara ve Python'lara dokunmaz.
- **Site kur'un açtığı deneme sitesi program kapandıktan sonra da çalışıyordu.** Artık programla birlikte kapanır. Siteyi yeniden açmak için ajana "siteyi çalıştır" deyin.
- Yarıda kalan güncelleme kurulu sürümü bozmaz. Yeni sürüm yanda hazırlanıp denetlenir, ancak ondan sonra eskisinin yerine geçer.

### Değişen

- **Windows'ta güncelleme her şeyi silip yeniden kurmuyor.** Değişmeyen dosyalar yerinde kalır, yalnızca değişenler yazılır.
- Program içinden güncellerken karşılama sayfaları çıkmaz, kurulum bitince program kendiliğinden açılır. Bu ve küçük güncelleme paketi, 1.19.2 kurulduktan sonraki güncellemelerde geçerlidir: o sürümlerde tam paket yerine yalnızca değişen dosyalar iner.

## 1.19.1 (31 Aralık 2026)

### Düzeltilen

- **Görsel motoru açılmıyordu (kod 103).** Görsel modelini program henüz Evren Studio adını taşırken (1.15.0 ve öncesi) kuranlarda motor, artık bulunmayan eski program klasöründeki Python'u arıyor ve "did not find executable" hatası veriyordu. Yeni sürüm bunu kendiliğinden onarır; modeller ve bileşenler yeniden inmez, bir şey yapmanız gerekmez.
- Aynı onarım sonradan güncellenen RAG-Anything ile Site kur'un Python projelerinde de yapılır. Program ileride başka klasöre kurulursa da geçerlidir.
- Python ortamı onarılamayacak durumdaysa görsel modeli "kurulu" görünmez; **Kur** düğmesi ortamı (ComfyUI ve PyTorch, birkaç GB) yeniden kurar, inmiş modeller kalır.
- **Motor teşhis** skill'i bu hatayı tanır ve ne yapılacağını yazar.

## 1.19.0 (31 Aralık 2026)

Yedi açık kaynak projeden seçilen yetenekler eklendi, Turbo daha az soruyor.

### Yeni

- **Tarayıcı ajanı (isteğe bağlı).** Birkaç siteyi gezip bilgi toplar, karşılaştırır ve kaynak adresleriyle yazar. Ayrı ve boş bir tarayıcı penceresi kullanır, her seferinde onayınızı ister; giriş yapmaz, satın almaz, mesaj göndermez. [browser-use](https://github.com/browser-use/browser-use) üzerine kuruludur (MIT).
- **HTML'den video (isteğe bağlı).** Hareketli yazılı tanıtım, açıklama ve sosyal medya videosu yapar: yatay, dikey veya kare; mp4, webm veya gif. Kendi ses dosyanızı ekleyebilirsiniz. [HyperFrames](https://github.com/heygen-com/hyperframes) üzerine kuruludur (Apache-2.0).
- **Uygulama inceleme (isteğe bağlı).** Bir programın içine çalıştırmadan bakar: bağlandığı adresler, kütüphaneler, unutulmuş anahtarlar, iki sürüm arasındaki fark. [rea](https://github.com/morluto/rea) üzerine kuruludur (MIT).
- **Uzun görev planı.** Büyük işi adımlara böler, her adımı kanıtıyla kaydeder, takılınca yolu değiştirir. Plan projede durur; başka gün "kaldığımız yerden devam et" diyebilirsiniz. [AutoGPT](https://github.com/Significant-Gravitas/AutoGPT) klasik sürümünün yönteminden uyarlandı (MIT).
- **GitHub ve V2EX oku.** Açık depo arar, README, dosya ve tartışmaları okur. Giriş gerekmez. [Agent-Reach](https://github.com/Panniantong/Agent-Reach) projesinden uyarlandı (MIT).
- **Altı günlük iş skill'i:** sürüm notu yazma, toplantı analizi, dosya düzenleme (önce plan, sonra geri alınabilir taşıma), özgeçmişi ilana uyarlama, çekiliş, kurum içi duyuru ve rapor. [awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) koleksiyonundan uyarlandı (Apache-2.0).
- **OmniRoute desteği.** Birden çok API anahtarını tek adreste toplayan [OmniRoute](https://github.com/cheaper-inference/OmniRoute) kuruluysa **Ayarlar > Model ve API** sayfasından seçilir. Program NogAi ile gelmez, kendiniz kurarsınız.

### Değişen

- **Turbo daha az soruyor.** Turbo açıkken şunlar artık sorulmaz:
  - Proje klasöründe adı açıkça yazılan dosya veya klasörü silme. Silinenler önce yedeğe alınır, **Hepsini geri al** geri getirir. `node_modules` gibi yeniden üretilen klasörler yedeğe alınmaz.
  - `curl` ile herkese açık bir sayfayı yalnızca okuma.
  - Blender modelini çalıştırma, PyTorch ve XGBoost kurma (ekran kartı sürümü hariç), herkese açık siteyi tarama, proje klasörünün içindeki taşıma planını uygulama.
- **Aynı şey ikinci kez sorulmasın diye yeni düğme.** Bir siteye istek gönderen veya proje dışındaki tek bir klasörü kullanan komutta, ayrıca ekran görüntüsü almada **Bu sohbette … için hep izin ver** çıkar. İzin yalnızca o site veya klasör içindir, sohbet değişince veya Turbo kapanınca geçmez.
- Yedeği alınamayan silme, internete yayımlama, ücretli servis, sistem değişikliği, ekranda tıklama ve yazma Turbo'da da her seferinde sorulur.
- İsteğe bağlı skill sayısı dörde çıktı. Hiçbiri kutusu işaretlenmeden inmez.
- OmniRoute bilgisayarınızda çalışsa da yerel model sayılmaz, çünkü istekler internete gider. Anahtarsız ve resmî olmayan yolları listede gösterilmez.

### Düzeltilen

- Claude Desktop'a ekledikten sonra yandaki düğme "Bağlantıyı aç" olarak kalıyordu; artık "Bağlantıyı kapat" yazar.

## 1.18.0 (31 Aralık 2026)

### Yeni

- **Kod haritası her sohbette açık.** Yazılım projesi olan bir klasörde NogAi, siz istemeden kodun haritasını kullanır: hangi işlevin nerede olduğunu, kimin çağırdığını ve değişirse nerelerin etkileneceğini değişiklikten önce denetler. Belge ve akademik klasörlerde devreye girmez.
- "Bu projeyi tanıt" veya "bunu değiştirirsem ne bozulur?" diye de sorabilirsiniz. İsterseniz tarayıcıda açılan, internetsiz çalışan bir harita üretir.
- Harita bilgisayarınızda çıkarılır ve API anahtarı istemez. Bulunan satırlar yanıt için sohbet modelinize gider. İlk kullanımda bir kez onayınızla yaklaşık 30 MB iner. **Ayarlar > Skill'ler > Kod haritası** satırından kapatabilirsiniz.
- Açık kaynak [Graphify](https://github.com/Graphify-Labs/graphify) üzerine kuruludur (Apache-2.0).

### Değişen

- Kod haritasını daha önce paketten kurduysanız artık uygulamayla gelen kullanılır; onayı yeniden sorulmaz. Kendiniz kapattıysanız kapalı kalır.

## 1.17.0 (31 Aralık 2026)

### Yeni

- **NogAi skill'leri Claude Desktop'ta.** **Ayarlar > Claude Desktop** sayfasındaki **Claude Desktop'a ekle** düğmesi skill'lerinizi Claude Desktop'a araç olarak ekler. Claude Desktop'ta yazarsınız, işi bu bilgisayardaki NogAi Studio yapar. NogAi Studio açık olmalıdır.
- Bu yoldan gelen dosya değişikliği, komut ve internete gönderme istekleri NogAi Studio penceresinde onayınıza gelir. Turbo ve "sormadan uygula" ayarları bu bağlantıda geçerli değildir. Bağlantı kapalı gelir, istediğiniz an kapatılır.
- **Anlamsal arama (isteğe bağlı).** **Ayarlar > Skill'ler** sayfasında işaretsiz bir kutu olarak gelir. İşaretlerseniz yaklaşık 270 MB iner ve NogAi dosyalarınızda sözcüğe değil anlama göre arar: "araç kiralama gideri" sorusu "oto kirası" yazan sayfayı da bulur, dosya adını ve sayfa numarasını gösterir. PDF, Word, PowerPoint, Excel ve metin dosyalarıyla, Belgeler sayfasındaki koleksiyonlarla çalışır.
- Anlamsal aramada vektörler bilgisayarınızda, yalnızca sizin dosyalarınızdan hesaplanır. Bulunan bölümler yanıt için sohbet modelinize gider. İşaretlemezseniz hiçbir şey inmez; indirilenleri skill'in **Ayrıntılar** sayfasından silebilirsiniz.

### Kaldırılan

- **Claude Code ile çalışma seçeneği.** NogAi Studio içinde Claude, API anahtarıyla çalışmaya devam eder; aboneliği olanlar Claude Desktop bağlantısını kullanır. Kaldırılan seçeneği kullanıyorsanız uygulama ilk açılışta yeni model seçmenizi ister. Sohbetleriniz ve dosyalarınız durur, ücretli bir API'ye kendiliğinden geçilmez. Codex, Antigravity ve Copilot değişmedi.

## 1.16.0 (31 Aralık 2026)

### Yeni

- **Uygulamanın adı artık NogAi Studio**, simgesi de yenilendi. Evren API'nin adı ve kullanımı değişmedi.
- **Skill'ler GitHub'dan gelir ve güncellenir.** Uygulama açılışta [github.com/purkusur-pixel/NogAi](https://github.com/purkusur-pixel/NogAi) deposuna bakar. Yeni veya güncel skill varsa haber verir, istediğinizi kurarsınız. Aynı liste ikinci kez sorulmaz, kenardaki Skill'ler satırında sayısı durur.
- **Hepsini güncelle** düğmesi bütün skill güncellemelerini tek seferde kurar. Hazır gelen skill'ler de güncellenir; skill sayfasından uygulamayla gelen sürüme dönebilirsiniz.
- **Uygulama güncellemesi de aynı depodan gelir.** Kaynak baştan hazırdır, bir şey yazmanız gerekmez. Yeni sürüm varsa solda **Güncelleme al** çıkar, siz onaylayınca kurulur.
- Mac için `.dmg` kurulum dosyası.

### Değişen

- Eski **Evren Studio** kurulumunun yerine geçer. Ayarlar, anahtarlar, sohbetler ve skill'ler olduğu yerde kalır ve kullanılmaya devam eder. Açtığınız günlük haber görevi de yeni programa taşınır.
- Proje hafızası yeni projelerde `NOGAI.md` dosyasıdır. Klasörde `EVREN.md` varsa o kullanılmaya devam eder.
- Görev çubuğuna sabitlediğiniz eski simge çalışmazsa kaldırıp NogAi Studio'yu yeniden sabitleyin.

## 1.15.0 (31 Aralık 2026)

### Yeni

- **Linux ve Mac sürümleri:** Evren Studio artık Ubuntu 22.04 ve üstü, Debian 12 ve üstü (`.deb`) ile macOS 14 ve üstünde (Apple Silicon ve Intel) çalışır. Python ve skill kütüphaneleri paketin içindedir. RAG-Anything Intel Mac paketinde yoktur, orada basit arama kullanılır.
- Linux ve Mac'te kitap okuma ve OCR bilgisayarın ücretsiz sesini ve Tesseract'ı kullanır, günlük haber taraması sistemin zamanlayıcısına eklenir, tarayıcı işleri kurulu Edge, Chrome, Chromium veya Brave ile yapılır.
- **Tek ekran: ajan ekranı.** Uygulama açılırken ve proje değiştirirken kod düzenleyicisi görünüp kaybolmaz. Ekran hazır olana kadar yalnızca Evren simgesi görünür, ardından doğrudan ajan ekranı gelir.
- **Belge koleksiyonları Ayarlar > Belgeler sayfasında:** eklediğiniz belgeleri görür, yenisini ekler, koleksiyonu silersiniz.
- **Eklenti arama** Proje gereksinimleri sayfasının içinde. Ayrı bir panel açılmaz.
- `Ctrl+N` yeni sohbet açar.
- **Sohbetten GitHub'a gönderme:** "bu klasörü kullanici/depo deposuna gönder" yazınca Evren dosyaları depoya gönderir. Depo yoksa onayınızla özel olarak açar. Klasör o depoya bağlanır, sonra yalnızca "gönder" yazmanız yeter.
- **Herhangi bir depodan indirme:** "kullanici/depo deposunu indir" yazın. Herkese açık depolar için hesap gerekmez. Aynı depoyu yeniden isterseniz klasör güncellenir.
- **Ayarlar > GitHub ve depolar:** GitHub, GitLab, Codeberg/Gitea ve başka Git sunucuları bağlanır. Klasörü seçip deposunu yazabilir, isterseniz **Sormadan gönder** kutusunu işaretleyebilirsiniz.
- Gönderilecek dosyalar ve deponun herkese açık olup olmadığı önce bir kartta gösterilir. Şifre dosyaları gönderilmez, anahtara benzeyen metin bulunursa her durumda sorulur. Depodaki değişikliklerin üzerine zorla yazılmaz.
- **Uygulama kendini GitHub'dan günceller:** deponun Releases sayfasındaki en yeni sürüm bulunur; Windows, Linux ve Mac'te bilgisayara uygun dosya iner, doğrulanır ve kurulur.
- Bilgisayarda Git yoksa taşınabilir sürümü onayınızla iner.

### Düzeltilen

- Dar pencerede dosya önizlemesi ekranın dışına taşıyordu.
- Yanda dosya açıkken ajan ekranının üstünde görünen sekme kaldırıldı, terminal bölmesi sadeleşti.

### Kaldırılan

- Klasik kod düzenleyicisi, `Ctrl+Shift+L` kısayolu, dosya gezgini, arama, Git, hata ayıklama ve eklenti yan çubukları, menü çubuğu ve durum çubuğu.

## 1.14.1 (30 Aralık 2026)

### Düzeltilen

- **Skill dosyaları artık ek izin istemeden okunur.** Skill'ler proje klasörünün dışında durduğu için Evren kendi skill dosyasında "çalışma klasörünün dışında" hatası alıyor, Turbo açıkken bile izin soruyordu. Bu, hazır skill'lerde ve sonradan eklediğiniz skill'lerde düzeldi. Yalnızca açık skill'lerin klasörleri okunur, değiştirilemez. Proje dışındaki öteki klasörler eskisi gibi kapalıdır.
- Turbo açıkken Evren bir skill dosyasını komut satırından çalıştırmaya kalkarsa size sormadan önce skill'in kendi aracına yönlendirilir.

### Yeni

- Yok.

### Kaldırılan

- Yok.

## 1.14.0 (30 Aralık 2026)

### Yeni

- **Ajan çalışırken öteki sohbetleri gezebilirsiniz.** Sohbet okunmak üzere açılır, süren iş kesilmez. Alttaki **Çalışan sohbete dön** düğmesi sizi işe geri götürür, onayınız beklenirse aynı yerde yazar. Aynı anda ikinci iş başlatılmaz.
- **Rapor çok daha az adımda dolar:** Evren artık 4-6 başlığı bir kerede doldurur, her birini ayrı kaydeder, sonra sayfayı yenileyip yazıların kaldığını denetler. Önceden her başlık için birkaç model turu gerekiyordu. Dolu kutunun üzerine siz istemeden yazılmaz.
- **Tariften insan modeli:** "yürüyen birini modelle" yazınca giyimli, iskeletli ve hareketli insan kurar. Yaş, boy, kilo, giysi, saç, renk ve hız tarif edilebilir; yürür, koşar veya durur.
- **Çok kişili sahne:** "köy kahvesinde oturan 4 adamdan biri bir anda zıplamaya başlasın" gibi sahneler kurar. En çok 8 kişi, her birinin hareketi ve zamanı ayrıdır: oturma, ayakta durma, zıplama, alkış, el sallama, yürüme, koşma. Köy kahvesi hazır gelir.
- **Tariften çizgi film:** hikâyeyi yazınca dikey (Shorts), kare veya yatay animasyon üretir. Dört tarz vardır: kalın konturlu çizgi film, koyu ve parlayan anlatım, parşömene çizim, kürklü 3B hayvan masalı. Karakterler yürür, konuşur, sevinir, üzülür; kelime kelime Türkçe altyazı eklenir. İstenirse Evren'in konuşma modeliyle seslendirilir.
- **Filmi düzeltme:** "2. sahne gece olsun" gibi istekler yalnız o sahneyi değiştirir. Listede olmayan nesneler tarifle çizilir.
- **Eşya ve sahne:** istenen başka nesneleri Blender koduyla modeller, çalıştırmadan önce onay sorar.
- **Müdahale:** değişiklik sohbetten istenir veya `.blend` dosyası Blender'da elle düzenlenir. Elle değiştirdiğiniz dosya yeniden sohbete verilebilir, aslı korunur.
- Çıktılar: `.blend`, GLB, resim ve video. Blender ayrıca kurulmalıdır (ücretsiz, en az 4.0).
- **Örnekler** düğmesine "3B model" ve "Çizgi film" bölümleri eklendi.

### Düzeltilen

- **Uzun sohbette ilk yanıt 5 dakika gecikebiliyordu.** Eski yazışmayı özetleyen model yanıt vermezse artık en çok 45 saniye beklenir, iş kendiliğinden sürer.
- **Uzun işlerde istekler hafifledi:** konuşmanın baştaki bölümü daha seyrek değişir, sunucu önbelleğinden okunan pay artar.
- Formda iki tıklama adımı seçici yazımı yüzünden hata veriyordu (`div[nth-of-type(2)]`), artık çalışır.
- Site aramasında kısa sayfalar bütünüyle gelir, aynı sayfanın yeniden açılması gerekmez.
- API sayfasında "Kendi ölçüm" seçilince kutular 0 × 0 başlıyordu, artık 1024 × 1024 başlıyor.

### Kaldırılan

- Yok.

## 1.13.0 (29 Aralık 2026)

### Yeni

- **Kendi görsel ölçünüz:** API ve Yerel sayfalarında en ve boyu piksel olarak yazarsınız (16-8192, örneğin 230 × 500 veya 4000 × 200), dosya tam o ölçüde çıkar. Servis o oranda çizemiyorsa kenarları kesmeyi veya boşluğu doldurmayı seçersiniz.
- API'de **Kaç görsel** elle yazılabilir, bir seferde en çok 40 görsel.

### Düzeltilen

- Yerelde FLUX.2 klein çok uzun ölçüleri kırpmadan, istenen oranda çizer.

### Kaldırılan

- Yok.

## 1.12.0 (29 Aralık 2026)

### Yeni

- **Raporu tek seferde doldurma (KİDR gibi):** Evren rapordaki başlıkları okur, her birini doldurup ayrı ayrı kaydeder ve arada durmadan sonuna kadar gider. Raporu göndermez. Hazır istem: **Örnekler > Rapor doldurma**.
- **Siteyi bir kerede tarama:** verdiğiniz sitenin alt sayfalarını okur, her başlık için ilgili bilgiyi ve kanıt olacak gerçek adresi bulur.
- **Bir kez izin:** tarayıcı onayında **Bu sohbette hep izin ver** seçilince o sitede okuma, doldurma ve kaydetme yeniden sorulmaz. Gönder, Sil gibi düğmeler ve dosya yükleme hep sorulur.
- **Tıklanabilir kanıt bağlantısı:** metin düzenleyicili kutulara bağlantı olarak yazılır.
- **Kaldığı yerden sürme:** kaydedilen başlıklar `rapor-ilerleme.md` dosyasına yazılır. İş kesilirse "devam et" yazmanız yeterlidir.

### Düzeltilen

- **Model takılınca iş bitmiyor.** Yanıt boş gelirse, yarıda kesilirse veya model 8 dakika yalnızca düşünürse Evren aynı adımı en çok 3 kez yeniden dener. Önceki çalışmada 26 dakika beklenip iş yarım kalmıştı.
- Uzun sayfanın yalnızca başı okunuyordu, model kalanı için onlarca betik yazıyordu. Artık sayfanın tamamı bölüm bölüm okunur, kapalı sekmeler de içindedir.
- Kaydet'e basınca çıkan "Emin misiniz?" sorusu kendiliğinden iptal ediliyordu. Artık soru okunur, isteğinize uyuyorsa onaylanır.
- Rakamla başlayan alan adları bulunamıyordu.

### Kaldırılan

- Yok.

## 1.11.0 (29 Aralık 2026)

### Yeni

- **Sayfada "burası" diye gösterme:** Evren'in açtığı tarayıcı penceresinde "nereye tıklayacağım, göster" yazın. Evren yeri kırmızı çerçeveye alır ve yanına ne yapacağınızı yazar. Birkaç adım varsa sırayla numaralar. İşareti "işaretleri kaldır" diyerek silersiniz.
- **Google anketi tek seferde:** istediğiniz anketi veya puanlı testi kuran kodu yazar. Kurulum sayfasında "Kodu kopyala" düğmesi ve nereye tıklanacağını gösteren çizim vardır. Formu, kodu siz çalıştırınca Google hesabınızda oluşturur.
- **Tek soru listesinden bütün dosyalar:** Word ve PDF sınav kâğıdı, animasyonlu web testi, Kahoot, Wayground (Quizizz), Anki, Moodle, H5P ve Scratch oyunu.
- **GeoGebra, Desmos, Colab ve Excalidraw** için hazır dosya.
- **Ücretsiz araç rehberi:** 33 araç; sınırı, adresi ve Evren'in o araç için ne üretebildiği yazar.
- **Örnekler** düğmesine "Eğitim araçları" bölümü eklendi.

### Düzeltilen

- Yok.

### Kaldırılan

- Yok.

## 1.10.1 (29 Aralık 2026)

### Düzeltilen

- **Tarayıcı artık kapanmıyor.** Evren'in açtığı pencere iş bitince açık kalır. Girişi siz yaparsınız, Evren aynı oturumda sürdürür.
- Videoda geçiş yazısı başlık yazısının üstüne binmiyor. Video şablonu, ".mp4" yazılmadan verilen video adını da kabul ediyor.

### Yeni

- **Form doldurma:** Evren sayfadaki kutuları, listeleri ve metin düzenleyicileri bulup doldurur. Kaydet ve Gönder düğmelerine siz isteyince basar, şifre yazmaz.
- **Bütün debug raporları tek dosyada:** sohbetin üç nokta menüsünden indirilir.

### Kaldırılan

- Yok.

## 1.10.0 (29 Aralık 2026)

### Yeni

- **Örnek istemler:** boş sohbette **Örnekler** düğmesi hazır istemleri türlerine göre gösterir. Birine tıklayın, köşeli parantezli yerleri doldurup gönderin.
- **Klasörden video:** "bu klasördeki resimlerden video yap" demeniz yeterlidir. Geçişler rastgele veya türüne göre seçilir (yumuşak, kayan, şekilli, hareketli), geçiş süresi saniye olarak yazılır.
- **Resimlere ve geçişlere yazı:** videonun başına, resimlerin üzerine ve geçişlere yazı eklenir.
- **Video şablonu:** beğendiğiniz videonun ayarlarını şablon olarak kaydedip başka resimlerle yeniden kullanırsınız.
- **Bir kez yaz, çok çeşit üret:** Üret sekmesinde istemi bir kez yazarsınız, çeşitler sırayla üretilir ve metin kutusu o an çizileni gösterir. Çeşitleri model yazar ya da şablon dosyasından Python hazırlar. İki örnek şablon dosyası içindedir.
- **GitHub Copilot CLI ana model olarak seçilebilir.** Evren API ve öteki seçenekler yerinde duruyor.
- **ChatGPT aboneliğiyle görsel:** resmi Codex programıyla çalışır, isteğe bağlıdır. **Ayarlar > Skill'ler > Görsel bul, değiştir, görsel ve video üret** bölümünde "ChatGPT aboneliğimle üret (evet yazın)" alanına `evet` yazınca açılır.
- **Gemini'ye sor**, API anahtarı yoksa kurulu Antigravity CLI programını kullanır.
- **Güncelleme notları** bu sayfada ve kurulum dosyasının yanında.

### Düzeltilen

- Bir iş 30'dan çok dosya ürettiğinde sonuç dosyası listeden düşebiliyordu.
- Uygulamanın içindeki Kılavuz sayfası eski kalmıştı, yenilendi.
- Düzenleyici Türkçe harfleri sarı kutuyla işaretlemiyor.

### Kaldırılan

Yapay zekâ servislerinin koşulları web sitelerinin programla kullanılmasına izin vermiyor; hesabınız kısıtlanabilir. Bu yüzden:

- **Gemini sitesini tarayıcıda açma** ve onun Chrome eklentisi kaldırıldı. Yerine API anahtarı veya Antigravity CLI var. Eklentiyi daha önce kurduysanız `chrome://extensions` sayfasından kaldırabilirsiniz.
- **Görsel istemini ChatGPT, Gemini veya Midjourney sitesinde açma** kaldırıldı. Yerine Codex programı veya API var.
- **Tarayıcı kontrolü**, ChatGPT, Gemini, Claude, Copilot, Grok, Perplexity, Midjourney ve benzeri siteleri artık açmıyor.
- **Google Akademik'te otomatik arama** kaldırıldı. Sayfa açılır, sözcükleri siz yazarsınız; sonucu düğmeyle aktarırsınız.

Midjourney'nin herkese açık resmi API'si yok, bu yüzden uygulamada da yok. NotebookLM'in (yeni adı Gemini Notebook) resmi API'si Kasım 2026'da önizlemeye açıldı, ama yalnızca not defteri açıp kaynak ekliyor; ses veya video ürettirmiyor. Evren Studio'ya eklenmedi.

## 1.9.0 (28 Aralık 2026)

- Hazır sayfadaki çizimleri yeniden üretmeden ayrı PNG olarak kaydetme, saydam arka plan.
- Önceki görseller listesi, sağ tıkla referans yapma ve büyütme, üretim bitince bildirim.

## 1.8.0 (28 Aralık 2026)

- Elle görsel ölçüsü, fotoğrafın ölçüsünü alma, kendi biçiminizi saklama.
- Çeşit kutusu, asset şablonu, birden çok şablon görseli.

## 1.7.0, 1.7.1 ve 1.7.2 (27-28 Aralık 2026)

- **API / Yerel** seçimi, Ollama ile bilgisayarda çalışma, uygulama içi kılavuz.
- Görsel modeli de API veya Yerel olarak seçilir.
- Görsel motorunun açılışta takılması düzeltildi, teşhis aracı eklendi.

## 1.0.0 - 1.6.0 (22-23 Aralık 2026)

- Ajan ekranı, kendi API anahtarınız, skill ekleme ve paylaşma, RAG-Anything.
- Akademik arama, kaynakça, makale düzenleme, veri analizi ve makine öğrenmesi.
- Claude Code, Codex ve Antigravity CLI ile çalışma, Turbo, haber ve sosyal medya araması.
- Tariften çalışan proje kurma, modellerin iş bölümü, yerel görsel üretme ve eğitme.
