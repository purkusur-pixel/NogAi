<h1 align="center"><img src="simge.png" width="96" alt=""><br>NogAi Studio</h1>

<p align="center"><b>Türkçe yazarak iş yaptırdığınız, bilgisayarınıza kurulan bir yapay zekâ programı.</b></p>

<p align="center"><a href="../../releases/download/v1.20.2/NogAiStudio-Kurulum-1.20.2.exe"><img src="gorseller/indir.png" width="480" alt="Windows için hemen indir"></a></p>

<p align="center">Sürüm 1.20.2 · <a href="GUNCELLEME-NOTLARI.md">Yenilikler</a> · <a href="https://nogai.com.tr">nogai.com.tr</a></p>

<p align="center">
<a href="../../releases/download/v1.20.2/NogAiStudio-Kurulum-1.20.2.exe"><img src="gorseller/indir-windows.png" width="162" alt="Windows 10 ve 11 için indir"></a>
<a href="../../releases/download/v1.20.2/NogAiStudio-1.20.2-mac-arm64.dmg"><img src="gorseller/indir-mac.png" width="162" alt="Mac, M1 ve sonrası için indir"></a>
<a href="../../releases/download/v1.20.2/NogAiStudio-1.20.2-mac-x64.dmg"><img src="gorseller/indir-mac-intel.png" width="162" alt="Mac, Intel işlemci için indir"></a>
<a href="../../releases/download/v1.20.2/NogAiStudio-1.20.2-linux-x64.deb"><img src="gorseller/indir-linux.png" width="162" alt="Ubuntu ve Debian için indir"></a>
</p>

<p align="center">Düğmeye basınca dosya iner. İndirdikten sonra: <a href="#kurulum">nasıl kurulur?</a></p>

<p align="center"><a href="#skilller">Skill'ler</a> · <a href="#görsel-ve-video-modelleri">Görsel modelleri</a> · <a href="#sık-sorulanlar">Sık sorulanlar</a></p>

> [!IMPORTANT]
> **NogAi Studio, Evren API anahtarı alındığında kullanılabilir.** Programda ve bu depoda hazır anahtar yoktur. Herkes kendi anahtarını alır ve programa bir kez girer. Nasıl alınacağı [aşağıda](#evren-api-anahtarı) yazıyor.
>
> Evren API anahtarınız yoksa onun yerine kendi ChatGPT, Gemini veya GitHub Copilot hesabınızı [bağlayabilirsiniz](#evren-api-yerine-kendi-hesabınız). Claude hesabınız varsa NogAi'nin skill'lerini [Claude Desktop'ta kullanabilirsiniz](#claude-hesabınız-varsa-claude-desktop).

![NogAi Studio ana ekranı](gorseller/ana-ekran.png)

## NogAi Studio nedir?

Sohbet sitelerinde yapay zekâ size yalnızca yazı yazar; dosyayı hazırlamak, tabloyu düzenlemek, siteyi kurmak yine size kalır. NogAi Studio işi kendisi yapar.

Bilgisayarınızda bir klasör seçersiniz ve ne istediğinizi yazarsınız. Program o klasördeki dosyaları okur, gereken adımları sırayla uygular ve sonucu aynı klasöre dosya olarak bırakır: Word belgesi, sunu, Excel tablosu, grafik, video, web sitesi.

Kod bilmeniz gerekmez. Dosya değiştirmeden, komut çalıştırmadan ve internete bir şey göndermeden önce size sorar.

## Nasıl çalışır?

1. **Klasör seçersiniz.** Program o klasörde çalışır.
2. **İsteğinizi yazarsınız.** "Bu klasördeki üç makaleyi karşılaştırıp Word raporu hazırla."
3. **Program işi yapar.** O an ne yaptığını ekranda görürsünüz. Önemli adımlarda onay kartı çıkar, izin verir veya reddedersiniz.
4. **Sonucu alırsınız.** Dosya klasörünüzdedir. Beğenmediğiniz yeri yazarsınız, düzeltir.

<p align="center"><img src="gorseller/nasil-calisir.png" width="430" alt="İsteğinizi yazarsınız, NogAi Studio Evren API ile planlar, skill'ler işi yapar, önemli adımda onay ister, sonuç klasörünüze yazılır"></p>

![Sohbet ve onay kartı](gorseller/sohbet.png)

Yazıyı anlayan ve kararları veren yapay zekâ modeli internette, Evren API üzerinden çalışır. Program ise bilgisayarınızda çalışır. API anahtarı bu ikisini birbirine bağlar.

## Neler yaptırabilirsiniz?

| İstediğiniz iş | Yazabileceğiniz cümle |
|---|---|
| Kaynak taramak | "Yapay zekâ okuryazarlığı üzerine 2022 sonrası 20 makale bul, kaynakçasını APA ile yaz" |
| Makale düzeltmek | "Bu makaledeki yazım hatalarını izlenen değişikliklerle düzelt" |
| Sunu hazırlamak | "Bu rapordan 10 slaytlık sunu yap" |
| PDF düzenlemek | "Bu üç PDF'i birleştir, sayfa numarası ekle" |
| Tablo çözümlemek | "Bu Excel'deki satışları aylara göre karşılaştır, grafiğini çiz" |
| Soru hazırlamak | "Fotosentez konusunda 10 soruluk test hazırla, Kahoot dosyası ver" |
| Video yapmak | "`fotograflar` klasöründeki resimlerden müzikli video yap" |
| Çizgi film yapmak | "Tilki ile karganın hikâyesinden dikey çizgi film üret" |
| Web sitesi kurmak | "Öğrenci ve ders kaydı tutan bir site yap" |
| Haberleri özetlemek | "Bugün dünyada ne oldu? Kaynaklarıyla özetle" |
| Kitap taramak | "Bu kitaplarda ölçme değerlendirme geçen yerleri sayfa numarasıyla bul" |

Programda boş sohbeti açıp **Örnekler** düğmesine basarsanız konulara ayrılmış hazır cümleler çıkar.

## Örnek çıktılar

Aşağıdaki görsellerin hepsi programın skill'leriyle üretildi.

<table>
<tr>
<td width="50%" align="center"><img src="gorseller/koy-kahvesi.gif" alt="Köy kahvesinde oturan dört kişiden biri zıplıyor"><br><b>Blender modeli</b><br>"Köy kahvesinde oturan 4 adamdan biri bir anda zıplamaya başlasın"</td>
<td width="50%" align="center"><img src="gorseller/cizgi-film.gif" width="230" alt="Şapkasını arayan dede çizgi filmi"><br><b>Blender modeli</b><br>Hikâyeden altyazılı dikey çizgi film</td>
</tr>
<tr>
<td align="center"><img src="gorseller/afis.jpg" width="260" alt="Yapay zekâ ile araştırma günü afişi"><br><b>Afiş ve kapak tasarla</b><br>Etkinlik afişi</td>
<td align="center"><img src="gorseller/serce-ile-ayi.jpg" width="230" alt="Karda serçe ile ayı"><br><b>Blender modeli</b><br>Kürklü 3B hayvan masalı</td>
</tr>
<tr>
<td align="center"><img src="gorseller/zihin-haritasi.png" alt="Fotosentez zihin haritası"><br><b>Şema ve çizim</b><br>"Fotosentezin zihin haritasını çiz"</td>
<td align="center"><img src="gorseller/grafik.png" alt="Çember ve kübik eğri grafiği"><br><b>Matematik ve grafik</b><br>"x² + y² = 9 ile y² = x³ − 2x + 1 eğrilerini aynı grafikte çiz"</td>
</tr>
</table>

## Programı indir

Kendi bilgisayarınıza uygun dosyanın adına basın, inmeye başlar. Bütün sürümler [Releases](../../releases) sayfasındadır.

| Bilgisayarınız | İndirilecek dosya |
|---|---|
| Windows 10 veya 11 (64 bit) | [NogAiStudio-Kurulum-1.20.2.exe](../../releases/download/v1.20.2/NogAiStudio-Kurulum-1.20.2.exe) |
| Mac, Apple M serisi işlemci (M1 ve sonrası) | [NogAiStudio-1.20.2-mac-arm64.dmg](../../releases/download/v1.20.2/NogAiStudio-1.20.2-mac-arm64.dmg) |
| Mac, Intel işlemci | [NogAiStudio-1.20.2-mac-x64.dmg](../../releases/download/v1.20.2/NogAiStudio-1.20.2-mac-x64.dmg) |
| Ubuntu 22.04 ve üstü, Debian 12 ve üstü (64 bit) | [NogAiStudio-1.20.2-linux-x64.deb](../../releases/download/v1.20.2/NogAiStudio-1.20.2-linux-x64.deb) |

Mac'te macOS 14 veya üstü gerekir. İşlemcinizi Apple menüsü > **Bu Mac Hakkında** bölümünde görürsünüz.

## Kurulum

### Windows

1. `.exe` dosyasını indirip çift tıklayın. Yönetici parolası istemez.
2. Mavi bir uyarı çıkarsa **Ek bilgi**, sonra **Yine de çalıştır** deyin. Uyarı, dosyada ücretli yayıncı imzası olmadığı için çıkar.
3. Kurulum bitince Başlat menüsünden **NogAi Studio**'yu açın.

### Mac

1. `.dmg` dosyasını açın, **NogAi Studio** simgesini **Uygulamalar** klasörüne sürükleyin.
2. **Terminal** programını açıp şu satırı yapıştırın ve Enter'a basın. Bunu yalnızca bir kez yaparsınız:

   ```
   xattr -dr com.apple.quarantine "/Applications/NogAi Studio.app"
   ```

   Program Apple'a onaylatılmadığı için Mac ilk açılışta engeller. Bu komut yalnızca NogAi Studio'nun "internetten indi" işaretini kaldırır.
3. NogAi Studio'yu Uygulamalar klasöründen açın.

### Ubuntu ve Debian

Dosyayı indirdiğiniz klasörde terminal açıp şunu yazın:

```
sudo apt install ./NogAiStudio-1.19.4-linux-x64.deb
```

Program, uygulama menüsünde **NogAi Studio** adıyla görünür.

## Evren API anahtarı

API anahtarı, programın Evren'in yapay zekâ modellerini sizin adınıza kullanmasını sağlayan uzun bir şifredir. Anahtar girilmeden veya onun yerine [kendi hesabınız](#evren-api-yerine-kendi-hesabınız) bağlanmadan sohbet yanıt vermez.

1. [evren.ssyz.org.tr](https://evren.ssyz.org.tr) adresine e-Devlet ile girin.
2. Hesabınızdan bir API anahtarı oluşturup kopyalayın. Kota, ücret ve kullanım koşulları o sitede yazar.
3. NogAi Studio'yu açın, **API anahtarı gir** deyip anahtarı yapıştırın.
4. Sol alttaki klasör adına basıp çalışacağınız klasörü seçin.
5. İlk isteğinizi yazın.

**Anahtarınızı kimseyle paylaşmayın.** Sohbete, bir belgeye veya bu sayfanın Issues bölümüne yazmayın. Anahtar bilgisayarınızın şifreli kasasında durur; hazırladığınız dosyalara girmez.

## Evren API yerine kendi hesabınız

ChatGPT, Gemini veya GitHub Copilot hesabınız varsa NogAi Studio'yu Evren API anahtarı olmadan da kullanabilirsiniz. Program, bu şirketlerin resmi komut satırı programını bilgisayarınızda çalıştırır; yanıtları o program sizin hesabınızla alır. Kullanım, hesabınızın kendi sınırından düşer. Claude hesabı başka bir yoldan bağlanır, [aşağıda](#claude-hesabınız-varsa-claude-desktop) anlatılıyor.

### Hangi hesap olur?

| Hesap | Kurulacak resmi program | Ücretsiz hesapla | Ücretli hesapla |
|---|---|---|---|
| ChatGPT | [Codex CLI](https://learn.chatgpt.com/docs/codex/cli) | OpenAI'nin [plan sayfası](https://learn.chatgpt.com/docs/pricing) ücretsiz ve Go planlarında Codex CLI'yi saymıyor | Plus, Pro, Business |
| Google (Antigravity, Gemini modelleri) | [Antigravity CLI](https://antigravity.google/docs/cli/install) | Olur, sınırı düşüktür. [18 yaş ve desteklenen ülke koşulu](https://antigravity.google/docs/faq/) vardır | Google AI planları |
| GitHub Copilot | [Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/install-copilot-cli) | [Olur](https://github.com/features/copilot/plans), sınırı düşüktür | Bütün Copilot planları. Hesap kurumunuzdansa kurumun izin vermesi gerekir |

Planlar ve sınırlar değişebilir; güncel durum bağlantılardaki sayfalarda yazar.

### Nasıl bağlanır?

1. NogAi Studio'da **Ayarlar > Model ve API** sayfasını açın, üstte **API (internette)** seçili olsun.
2. **Kendi aboneliğinizle** başlığının altından hesabınıza uyanı seçin.
3. "Program bu bilgisayarda bulunamadı" yazıyorsa **Resmi kurulum sayfası** düğmesine basın ve programı oradaki adımlarla kurun. Sonra **Durumu yenile** deyin.
4. **Giriş yap** düğmesine basın. Açılan pencerede hesabınıza girin. Şifrenizi NogAi Studio'ya değil, şirketin kendi sayfasına yazarsınız.
5. **Durumu yenile** deyin. "Giriş yapılmış" yazınca sohbete dönüp isteğinizi yazın. Copilot giriş durumunu bildirmez, ilk iletinizde anlaşılır.

Yalnızca ChatGPT uygulamasının kurulu olması yetmez; tablodaki komut satırı programı gerekir.

### Bilmeniz gerekenler

- NogAi Studio şifrenizi ve giriş bilginizi okumaz. Dosya değiştirme ve komut çalıştırma yine sizin onayınıza gelir.
- Program çalışmazsa veya sınırınız dolarsa kendiliğinden ücretli bir API'ye geçilmez.
- "Program API anahtarıyla giriş yapmış" uyarısı görürseniz kullanım aboneliğinizden değil, API hesabınızdan ücretlendirilir.
- Hesabınız sohbeti ve dosya işlerini yürütür. Görseldeki yazıyı okuma, ses tanıma, çeviri gibi ek işler ve modellerin iş bölümü için ayrıca bir API anahtarı gerekir: **Ayarlar > Model ve API > Ek işler**.
- Hesabınızı başkalarıyla paylaşmayın. Şirketler hesabın yalnızca sahibi tarafından kullanılmasını ister; kurallara aykırı kullanımda erişiminizi kapatabilirler.
- NogAi Studio bu şirketlerin ürünü değildir ve onlarla bağlantısı yoktur.

### Antigravity kullanacaklar için

Google'ın [kuralları](https://antigravity.google/docs/faq/), değiştirilmemiş Antigravity CLI'nin başka bir programın içinden çalıştırılmasına ve ona ek araçlar bağlanmasına izin veriyor. NogAi Studio da bunu yapar: `agy` programını olduğu gibi çalıştırır, kendi araçlarını ona bağlar. Yasak olan, Antigravity giriş bilgisini alıp başka yazılımda kullanmak ve hesabı başkalarıyla paylaşmak veya satmaktır.

- Antigravity uygulamasının kurulu olması yetmez, **Antigravity CLI** (`agy`) de gerekir.
- `agy` ilk açılışta Google girişini tarayıcıda ister. Kişisel Google hesabı yeterlidir, ücretli plan daha yüksek sınır verir.
- Aynı giriş, **Gemini'ye sor** skill'inde Gemini API anahtarı olmadan da kullanılır.

### Antigravity'den NogAi Studio'yu kodla kontrol etme (MCP)

NogAi Studio, **Ayarlar > Antigravity (MCP)** sayfasındaki **Antigravity'ye ekle** düğmesiyle kendini Antigravity'ye `nogai-kontrol` MCP sunucusu olarak ekler. 14 araçla sohbet, ajan, onay, Turbo, skill, model/API ayarı, proje, güncelleme ve canlı JS/VS Code API kontrolü yapılabilir. Depodaki `NogAi-Antigravity-Kur.bat` dosyası aynı eklentiyi `~/.gemini/config/plugins/nogai-kontrol` klasörüne kurar. Python'dan kullanmak için `araclar/nogai_kontrol.py` içindeki `NogAiClient` sınıfına bakın.

### Claude hesabınız varsa: Claude Desktop

Claude'da yön terstir. Claude Desktop'ta yazarsınız, işi bilgisayarınızdaki NogAi Studio'nun skill'leri yapar. Claude hesabınız Claude Desktop'ta kalır, NogAi Studio girişinizi görmez.

1. [Claude Desktop](https://claude.com/download) programını kurup hesabınızla girin.
2. NogAi Studio'yu açın, çalışacağınız klasörü seçin.
3. **Ayarlar > Claude Desktop** sayfasında **Claude Desktop'a ekle** düğmesine basın.
4. Claude Desktop'ta açılan pencerede yüklemeyi onaylayın.
5. Claude Desktop'ta "NogAi skill'lerimi listele" yazarak deneyin. Sonra isteğinizi yazın: "NogAi ile bu klasördeki makaleden slayt hazırla."

**Pencere açılmazsa** Claude Desktop'ta **Settings > Desktop app** sayfasını açın, **Extensions** yanındaki **Manage** düğmesine basın (eski sürümlerde **Settings > Extensions**). İndirilenler klasöründeki `NogAi-Studio-Claude-Desktop.mcpb` dosyasını o sayfaya sürükleyip **Install** deyin.

- **NogAi Studio açık kalmalıdır.** Dosyalar orada açık olan klasörden okunur ve oraya yazılır.
- **Onay NogAi Studio penceresinde sorulur.** Dosya değiştirme ve komut çalıştırma her seferinde sorulur, Turbo bu yolda çalışmaz.
- **Çalışanlar:** açık olan bütün skill'ler, klasörde okuma, arama ve yazma, komut çalıştırma, belge araması, GitHub'a gönderme ve indirme, bilgisayarınızdaki görsel modeli.
- **Çalışmayanlar:** modellerin iş bölümü, eklenti kurma, yeni skill yazma.
- **Gizlilik:** NogAi'nin okuduğu dosyaların metni Claude Desktop'taki sohbete gider. API anahtarlarınız gitmez.
- Bağlantıyı aynı sayfadaki **Bağlantıyı kapat** düğmesiyle istediğiniz an kesersiniz.
- Kurum hesabınızda eklentiler kapalı olabilir; o zaman kurum yöneticinizin izin vermesi gerekir. Sınırlar Claude planınıza bağlıdır.
- Bu bağlantı yenidir ve şimdilik Windows ile Mac içindir. Sorun görürseniz [Issues](../../issues) sayfasına yazın.

Claude'u NogAi Studio'nun içinde kullanmak isterseniz [Claude API anahtarı](https://platform.claude.com) gerekir. Bu, Claude aboneliğinden ayrı ve ücretlidir.

### Başka servislerin anahtarı veya kendi bilgisayarınız

OpenAI, Gemini, Claude ve benzerleri kendi API anahtarınızla, Ollama modelleri anahtarsız ve kendi bilgisayarınızda çalışır. Yerel modeller güçlü bir bilgisayar ister ve daha çok hata yapar.

Birden çok API anahtarını tek adreste toplayan [OmniRoute](https://github.com/cheaper-inference/OmniRoute) programını kullanıyorsanız onu da aynı sayfadan seçebilirsiniz. NogAi Studio ile gelmez, kendiniz kurarsınız; istekler yine internete gider.

## Dosyalarınız ve güvenlik

- **Onay:** dosya değiştirme, komut çalıştırma ve internete gönderme önce size sorulur.
- **Turbo:** açarsanız program, seçtiğiniz klasördeki işleri tek tek sormaz; o klasörde adı açıkça yazılan bir dosyayı silmeyi de sormaz. Her istekten önce klasörün yedeği alınır, **Hepsini geri al** ile dönebilirsiniz. Büyük dosyalar (50 MB üstü) ve `node_modules` gibi yeniden indirilebilen klasörler yedeğe girmez.
- **Turbo'da da sorulanlar:** yedeği alınamayan veya toplu silme, klasörün dışındaki işler, internete gönderme ve yayımlama, ücretli servisler, sistem değişiklikleri. Bir site veya klasör için **Bu sohbette … için hep izin ver** derseniz yalnızca o sohbette bir daha sorulmaz.
- **Dosyalarınız nereye gider?** Dosyalar bilgisayarınızda kalır. İsteğiniz ve işin gerektirdiği dosya içeriği, yanıt üretilebilmesi için seçtiğiniz modele (varsayılan olarak Evren API'ye) gönderilir. Gizli belgelerle çalışırken bunu göz önünde bulundurun.
- **Yapay zekâ yanılabilir.** Kaynakları, sayıları ve önemli metinleri kullanmadan önce kontrol edin.

## Skill'ler

Skill, programa belirli bir işi öğreten hazır pakettir. "PDF araçları" skill'i PDF birleştirmeyi, "Veri analizi" skill'i tablo çözümlemeyi öğretir. Siz skill seçmezsiniz; isteğinizi yazınca program uygun olanı kendisi kullanır.

![Skill listesi](gorseller/skiller.png)

Aşağıdaki 55 skill programla birlikte gelir.

**İsteğe bağlı dört skill** kapalı gelir: Anlamsal arama, Tarayıcı ajanı, HTML'den video ve Uygulama inceleme. Bunlar ek dosya indirir. **Ayarlar > Skill'ler** sayfasında kutusunu işaretlemeden hiçbir şey inmez. Bu dördü ile Kod haritası şimdilik yalnızca Linux'ta denendi, Windows ve Mac'te sorun görürseniz bildirin.

**Kod haritası** açık gelir, yalnızca yazılım projesi olan klasörlerde devreye girer. Aynı sayfadan kapatabilirsiniz.

Bazıları ek bir şey ister: Blender modeli için Blender, teknik çizim için FreeCAD, görsel üretimi için ilgili servisin anahtarı. Eksik olanı program söyler.

### Akademik çalışma

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Akademik arama**<br>`akademik-arama` | Akademik veritabanlarında yayın arar, atıfları izler, açık PDF'leri indirir, kaynakça tutar. | 1.0.0 |
| **Kaynak denetimi ve kanıt**<br>`akademik-kanit` | Kaynağın gerçek olup olmadığını, geri çekilip çekilmediğini ve yazılan iddiayı destekleyip desteklemediğini denetler. Alıntılı kanıt tablosu çıkarır. | 1.0.0 |
| **Tarayıcıda akademik tarama**<br>`tarayici-tarama` | İzninizle kendi tarayıcınızda ve ağınızda akademik sitelerde arar, üniversite erişimiyle açılan yayın sayfasını okur. | 1.1.0 |
| **Makale düzenle**<br>`makale-duzenle` | Word makalesini izlenen değişikliklerle düzeltir, tutarlılığını denetler, hakem revizyonunu ve yanıt mektubunu hazırlar. | 1.0.0 |
| **Word belgesi**<br>`word-belgesi` | Makale, rapor, tez bölümü veya bildiriyi Word olarak yazar, atıf ve kaynakça ekler. | 1.0.0 |
| **Kitap tara, çevir, dinle**<br>`kitap-tara` | Birden çok kitabı konuya göre tarar, ilgili yerleri sayfa numarasıyla bulur, çevirir, MP3 olarak seslendirir. | 1.0.2 |
| **Özgeçmişi ilana uyarla (tailored-resume)**<br>`ozgecmis-uyarla` | Özgeçmişi iş veya akademik kadro ilanına göre düzenler, eksikleri gösterir, ön yazı hazırlar. | 1.0.0 |

### Belge, sunu ve PDF

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Belge şablonları**<br>`belge-sablonlari` | Hazır şablonlarla Word raporu ile ders ve proje sunusu üretir. | 1.0.0 |
| **Slayt oluştur**<br>`slayt-olustur` | Konudan veya belgeden düzenlenebilir PowerPoint sunusu hazırlar. | 1.0.0 |
| **PDF oluştur**<br>`pdf-olustur` | Rapor veya notu Türkçe karakter destekli PDF'e çevirir, PDF metnini okur. | 1.0.0 |
| **PDF araçları**<br>`pdf-araclari` | PDF birleştirir, böler, sıralar, dönüştürür; filigran, sayfa numarası, imza, karartma ve parola ekler. | 1.0.0 |
| **Tema uygula (theme-factory)**<br>`theme-factory` | Site, rapor, sunu veya PDF'e uyumlu renk ve yazı teması verir. 10 hazır tema vardır. | 1.0.0 |
| **Kurum içi duyuru ve rapor (internal-comms)**<br>`kurum-ici-yazi` | Haftalık durum özeti, yönetime rapor, duyuru, bülten ve sık sorulan sorular hazırlar. | 1.0.0 |

### Veri, matematik ve makine öğrenmesi

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Veri analizi**<br>`veri-analizi` | CSV, Excel, SPSS, SQLite ve Word tablolarını birlikte inceler, veritabanı sunucularına bağlanır; istatistik testleri ve grafik üretir. | 2.1.0 |
| **Makine öğrenmesi**<br>`makine-ogrenmesi` | Verinizi inceler, uygun makine öğrenmesi betiğini seçip çalıştırır, sonucu açıklar: tahmin, sınıflandırma, kümeleme, sinir ağı. | 1.0.1 |
| **Matematik ve grafik**<br>`matematik-grafik` | Denklem, türev, integral, matris ve olasılık sorularını adım adım çözer, fonksiyon grafiği ve etkileşimli görsel çizer. | 1.0.0 |

### Görsel, video ve 3B

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Görsel bul, değiştir, görsel ve video üret**<br>`gorsel-video-uret` | Açık lisanslı görsel bulur; OpenAI, FLUX, Google, Runway, Cloudflare ve Hugging Face ile görsel ve video üretir, var olan görseli değiştirir. | 1.3.1 |
| **Video ve slayt stüdyosu**<br>`video-studyo` | Video ve sesi keser, birleştirir, altyazı, yazı ve müzik ekler; fotoğraflardan geçişli video yapar. | 1.3.1 |
| **HTML'den video (hyperframes)**<br>`html-video` | İsteğe bağlıdır. Hareketli yazılı tanıtım, açıklama ve sosyal medya videosu yapar: yatay, dikey veya kare; mp4, webm veya gif. İşaretlenince yaklaşık 140 MB iner. | 1.0.0 |
| **Blender modeli**<br>`blender-model` | Tariften Blender'da çizgi film, dikey kısa video, insan ve 3B model üretir. | 1.2.0 |
| **Şema ve çizim**<br>`svg-cizici` | Şema, akış şeması, araştırma modeli, PRISMA, zaman çizelgesi, zihin haritası, logo ve afiş çizer. | 1.1.0 |
| **Teknik çizim**<br>`teknik-cizim` | Tarif edilen parçayı FreeCAD'de 3B model ve ölçülü teknik resim olarak çizer. | 1.0.0 |
| **Afiş ve kapak tasarla (canvas-design)**<br>`canvas-design` | Afiş, kapak, davetiye ve sosyal medya görselini PDF ve PNG olarak tasarlar. | 1.0.0 |
| **Kodla desen üret (algorithmic-art)**<br>`algorithmic-art` | Akış alanı, Voronoi, dalga ve karo gibi soyut desenleri kodla çizer. | 1.0.0 |
| **Görsel motoru teşhisi**<br>`motor-teshis` | Yerel görsel modeli açılmadığında veya yavaş kaldığında nedenini bulur. | 1.0.1 |

### Eğitim

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Eğitim araçları**<br>`egitim-araclari` | Google Forms testi; Word, PDF, Kahoot, Wayground, Anki, Moodle, H5P ve Scratch dosyaları; GeoGebra ve Desmos etkinlikleri hazırlar. | 1.0.0 |
| **Konu öğret (teach)**<br>`teach` | Bir konuyu birkaç oturumda kısa, etkileşimli derslerle öğretir ve ilerlemeyi tutar. | 1.0.0 |

### İnternet ve haber

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Web'de ara**<br>`web-arama` | İnternette güncel bilgi arar, sayfa okur, kaynaklı araştırma yapar. | 1.0.0 |
| **Dünya haberleri**<br>`haber-tara` | Türkiye, yerel basın, Arap dünyası, Asya, Avrupa ve uluslararası kaynakları tarayıp haberleri kaynaklı Türkçe özetler. | 1.0.0 |
| **Sosyal medyada ara**<br>`sosyal-ara` | X, YouTube, Facebook, Instagram, Reddit ve Ekşi Sözlük'te konu arar. | 1.0.0 |
| **Tarayıcı kontrolü**<br>`tarayici` | Gerçek tarayıcıda sayfa açar, tıklar, form doldurur, dosya yükler ve indirir. | 1.4.0 |
| **Tarayıcı ajanı (browser-use)**<br>`tarayici-ajani` | İsteğe bağlıdır. Birkaç siteyi kendisi gezer, bilgileri toplayıp karşılaştırır, sonucu adresleriyle yazar. Her seferinde onayınızı ister; giriş yapmaz, satın almaz, mesaj göndermez. İşaretlenince yaklaşık 35 MB iner. | 1.0.0 |
| **GitHub ve V2EX oku (Agent-Reach)**<br>`topluluk-oku` | GitHub'da açık depo arar; README, dosya ve tartışmaları okur. V2EX yazılım forumunu da okur. Giriş gerekmez. | 1.0.0 |
| **Gemini'ye sor**<br>`gemini-sor` | Gemini'ye soru sorar ve yanıtını işte kullanır. | 1.2.0 |

### Site ve yazılım

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Kod haritası**<br>`kod-haritasi` | Bir yazılım projesinde işlevlerin nerede tanımlı olduğunu, kimin çağırdığını ve değişirse nerelerin etkileneceğini gösterir. Harita bilgisayarınızda çıkarılır, API anahtarı istemez. İlk kullanımda onayınızla yaklaşık 30 MB iner. | 1.0.0 |
| **Site kur ve paket güvenliği**<br>`site-kur` | Tarif ettiğiniz siteyi arayüz, veritabanı ve yönetim paneliyle kurar, açar ve dener; paketlerdeki güvenlik açıklarını bulur. | 1.1.2 |
| **Python araçları**<br>`python-araclari` | 556 hazır Python aracı: podcast, anlatım videosu, sesli okuma, resim, veri, web, eğitim ve ofis işleri. | 1.0.0 |
| **Site deneme (webapp-testing)**<br>`webapp-testing` | Yazılan siteyi gerçek tarayıcıda dener: düğmeler, formlar, hatalar, telefon görünümü. | 1.0.0 |
| **Arayüz denetimi (web-design-guidelines)**<br>`web-design-guidelines` | Arayüzü erişilebilirlik, form, telefon görünümü ve hız kurallarına göre denetler. | 1.0.0 |
| **Kod inceleme (requesting-code-review)**<br>`requesting-code-review` | Biten kodu ikinci bir gözle inceler, hataları önem sırasıyla yazar. | 1.0.0 |
| **Sistemli hata ayıklama (systematic-debugging)**<br>`systematic-debugging` | Hatanın kök nedenini kanıtla bulur, sonra düzeltir. | 1.0.0 |
| **Önce test (test-driven-development)**<br>`test-driven-development` | Önce testi, sonra kodu yazar. | 1.0.0 |
| **Güvenlik sağlamlaştırma (security-and-hardening)**<br>`security-and-hardening` | Giriş, form, dosya yükleme ve veritabanı içeren kodda güvenlik açıklarını bulup kapatır. | 1.0.0 |
| **MCP sunucusu yaz (mcp-builder)**<br>`mcp-builder` | Bir API'yi veya veriyi başka yapay zekâ programlarına bağlayan MCP sunucusu yazar ve dener. | 1.0.0 |
| **Sürüm notu yaz (changelog-generator)**<br>`surum-notlari` | Projenin değişiklik geçmişinden kullanıcıların anlayacağı sürüm notu yazar. | 1.0.0 |
| **Uygulama inceleme (rea)**<br>`uygulama-incele` | İsteğe bağlıdır. Bir programın içine çalıştırmadan bakar: bağlandığı adresler, kütüphaneler, unutulmuş anahtarlar, iki sürüm arasındaki fark. Yalnızca kendi programlarınız veya incelemeye hakkınız olanlar içindir. İşaretlenince yaklaşık 100 MB iner. | 1.0.0 |

### Çalışma yardımcıları

| Skill | Ne yapar | Sürüm |
|---|---|---|
| **Anlamsal arama**<br>`anlamsal-arama` | İsteğe bağlıdır. Kendi dosyalarınızda sözcüğe değil anlama göre arar, dosya adını ve sayfasını gösterir. İşaretlenince yaklaşık 270 MB iner, hesap bilgisayarınızda yapılır. NogAi Studio 1.17.0 ve üstü. | 1.0.0 |
| **Dosya düzenle (file-organizer)**<br>`dosya-duzenle` | Dağınık klasörü düzenler, aynı dosyaları bulur. Önce planı gösterir, onayınızla taşır, geri alabilir; hiçbir şeyi silmez. | 1.0.0 |
| **Uzun görev planı (AutoGPT)**<br>`uzun-gorev` | Büyük işi adımlara böler, her adımı kanıtıyla kaydeder, başka gün kaldığı yerden sürdürür. | 1.0.0 |
| **Toplantı analizi (meeting-insights)**<br>`toplanti-analizi` | Toplantı dökümünden kararları, yapılacakları ve açık konuları çıkarır, konuşma paylarını hesaplar. | 1.0.0 |
| **Çekiliş (raffle-winner-picker)**<br>`cekilis` | Listeden, CSV'den veya Excel'den rastgele kazanan ve yedek seçer, tutanak hazırlar. | 1.0.0 |
| **Planımı sına (grill-me)**<br>`grill-me` | Planınızı veya fikrinizi zor sorularla sınar. | 1.0.0 |
| **İşi devret (handoff)**<br>`handoff` | Sohbetteki işi, başka bir sohbetin kaldığı yerden sürdürebileceği kısa bir dosyaya yazar. | 1.0.0 |
| **Masaüstü kontrolü**<br>`masaustu` | Fareyi ve klavyeyi kontrol eder, ekran görüntüsü alır. | 1.0.0 |
| **Yardımcı modeller**<br>`yardimci-modeller` | OCR, ses tanıma, uzun belge özeti ve çeviri işlerini Evren API'nin uygun modellerine yaptırır. | 1.0.0 |

### Yeni skill'ler nasıl gelir?

![Yeni skill bildirimi](gorseller/guncelleme.png)

Program açılırken bu depodaki skill listesine bakar. Yeni veya güncellenmiş skill varsa gösterir. Hangisini kuracağınıza siz karar verirsiniz; hiçbiri kendiliğinden kurulmaz. İnen paketin bozulmadığı ve değiştirilmediği kurulmadan önce denetlenir.

### Kendi skill'inizi paylaşmak

Yaptığınız skill'in bu listeye girmesini isterseniz depo sahibine öneri olarak gönderebilirsiniz. Ücretsiz bir [GitHub hesabı](https://github.com/signup) yeterlidir, kod yazmanız gerekmez.

**1. Skill'i dosyaya çevirin.** NogAi Studio'da **Ayarlar > Skill'ler** bölümünden skill'inizi açıp **Paketle ve paylaş** deyin. Bilgisayarınıza `.evrenskill` uzantılı bir dosya kaydedilir. Ayarlara girdiğiniz anahtarlar bu dosyaya konmaz; yine de skill'in içinde şifre veya kişisel bilgi olmadığını kontrol edin.

**2. Yükleme sayfasını açın.** GitHub'a giriş yapıp [paketler klasörünün yükleme sayfasına](../../upload/main/paketler) gidin. Programdaki **GitHub'daki skill'ler > Paketimi gönder** düğmesi de aynı sayfayı açar.

**3. Kendi kopyanızı oluşturun.** GitHub "Fork this repository" düğmesini gösterirse basın. Bu, deponun size ait bir kopyasını açar; asıl depo değişmez.

**4. Dosyayı bırakın.** `.evrenskill` dosyasını sayfaya sürükleyin. Alttaki kutuya skill'in ne yaptığını bir cümleyle yazın ve **Propose changes** düğmesine basın.

**5. Öneriyi gönderin.** Açılan sayfada **Create pull request** düğmesine, sonra aynı adlı düğmeye bir kez daha basın. "Pull request", değişiklik önerisi demektir.

Bundan sonra beklemeniz yeterlidir. Depo sahibi skill'i inceler; onaylarsa skill listeye girer ve herkesin programında görünür, uygun bulmazsa öneri kapatılır.

> [!NOTE]
> Bu depoya yalnızca sahibi yazabilir. Gönderdiğiniz öneri onaylanmadan depoda hiçbir şey değişmez.

Listeye girmesini beklemeden de paylaşabilirsiniz: `.evrenskill` dosyasını doğrudan arkadaşınıza gönderin, çift tıklayınca NogAi Studio'da açılır.

## Görsel ve video modelleri

Evren API yazıyı anlar ve işi yönetir, ama görsel veya video üretmez. Fotoğraf gibi görseller, çizimler ve kısa videolar için bir görsel modeli gerekir. Bu bölüm isteğe bağlıdır; programın geri kalanı görsel modeli olmadan da çalışır. Afiş, şema, grafik ve 3B animasyon için görsel modeli gerekmez.

![Görsel modeli ayarları](gorseller/gorsel-modeli.png)

İki yol vardır, **Ayarlar > Görsel modeli** sayfasından seçersiniz:

| | İnternette (API) | Kendi bilgisayarınızda (yerel) |
|---|---|---|
| Ücret | Servise göre görsel başına | Ücretsiz |
| Gereken | O servisin anahtarı | En az 8 GB bellekli ekran kartı, 15-20 GB boş disk |
| Yazınız ve görselleriniz | Seçtiğiniz servise gider | Bilgisayarınızda kalır |
| Kendi modelinizi eğitme | Yok | Var (12 GB bellekli kart önerilir) |
| Kimler için | Ekran kartı güçlü olmayanlar | Çok görsel üretenler, gizlilik isteyenler |

Ücretli bir servis kullanılacaksa program önce tutarı gösterir. Onaylamadan istek gönderilmez.

### Hugging Face nedir, nasıl bağlanır?

[Hugging Face](https://huggingface.co), binlerce yapay zekâ modelinin paylaşıldığı bir sitedir. NogAi Studio ile üç işe yarar: oradaki görsel ve video modellerini internet üzerinden kullanmak, sohbet modeli eklemek ve bilgisayarınıza model indirmek.

1. [huggingface.co/join](https://huggingface.co/join) sayfasından ücretsiz hesap açın.
2. NogAi Studio'da **Ayarlar > Model ekle** sayfasını açıp **Anahtar al** deyin. Tarayıcıda, gereken izni seçilmiş [anahtar sayfası](https://huggingface.co/settings/tokens/new?ownUserPermissions=inference.serverless.write&tokenType=fineGrained) açılır.
3. Anahtara bir ad verip oluşturun, kopyalayıp programdaki kutuya yapıştırın ve **Kaydet** deyin.
4. Sohbete "Hugging Face'teki görsel modellerini listele" veya "Qwen/Qwen-Image modeliyle deniz kenarında bir kedi çiz" yazın.

İnternetteki kullanımın ücreti Hugging Face hesabınızdan düşer. Bilgisayara indirilen modeller için ücret ve anahtar gerekmez.

### Hugging Face'te başlayabileceğiniz modeller

| Model | Ne için | Lisans |
|---|---|---|
| [Qwen/Qwen-Image](https://huggingface.co/Qwen/Qwen-Image) | Yazıdan görsel | Apache 2.0 |
| [Tongyi-MAI/Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) | Yazıdan görsel, hızlı | Apache 2.0 |
| [stabilityai/stable-diffusion-xl-base-1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) | Yazıdan görsel | Open RAIL++-M |
| [black-forest-labs/FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) | Yazıdan görsel, görsel değiştirme | Apache 2.0 |
| [Qwen/Qwen-Image-Edit-2511](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) | Var olan görseli değiştirme | Apache 2.0 |
| [Wan-AI/Wan2.2-T2V-A14B](https://huggingface.co/Wan-AI/Wan2.2-T2V-A14B) | Yazıdan video | Apache 2.0 |
| [Wan-AI/Wan2.2-I2V-A14B](https://huggingface.co/Wan-AI/Wan2.2-I2V-A14B) | Görselden video | Apache 2.0 |

Daha fazlası: [yazıdan görsel](https://huggingface.co/models?pipeline_tag=text-to-image&inference_provider=all), [görsel değiştirme](https://huggingface.co/models?pipeline_tag=image-to-image&inference_provider=all), [yazıdan video](https://huggingface.co/models?pipeline_tag=text-to-video&inference_provider=all), [görselden video](https://huggingface.co/models?pipeline_tag=image-to-video&inference_provider=all).

FLUX.1-dev, FLUX.2-dev ve FLUX.2-klein-9B gibi bazı modellerin lisansı ticari kullanıma izin vermez. Ürettiğiniz görseli satacaksanız önce modelin sayfasındaki lisansı okuyun.

### İnternetteki öteki servisler

| Servis | Programdaki modeller | Ne üretir | Anahtar sayfası |
|---|---|---|---|
| Cloudflare | FLUX.2 klein 4B, FLUX.2 dev | Görsel. Günlük ücretsiz kotası vardır | [dash.cloudflare.com](https://dash.cloudflare.com) |
| Black Forest Labs | FLUX 3 Image, FLUX 3 Image Klein | Görsel | [dashboard.bfl.ai](https://dashboard.bfl.ai) |
| OpenAI | GPT Image 2.6 Flare ve Sunburst | Görsel | [platform.openai.com](https://platform.openai.com/api-keys) |
| Google | Nano Banana 3, Gemini Omni 1.2 Flash | Görsel, video | [aistudio.google.com](https://aistudio.google.com/apikey) |
| Runway | Gen-4.5, Gen-4 Turbo | Video | [dev.runwayml.com](https://dev.runwayml.com) |
| ChatGPT aboneliği | GPT Image 2 | Görsel. Ayrı API ücreti yoktur, aboneliğinizin sınırından düşer | [Codex programı](https://learn.chatgpt.com/docs/codex/cli) |

Hepsine gerek yoktur, biri yeter. Denemek için Cloudflare'in ücretsiz kotası uygundur.

### Kendi bilgisayarınızda görsel üretmek

**Ayarlar > Görsel modeli > Yerel** sayfasında modelin yanındaki **Kur ve indir** düğmesine basın. Gereken her şey bir kez iner, sonra internetsiz ve ücretsiz üretirsiniz. Anahtar gerekmez.

| Model | Özelliği | Ekran kartı belleği | Lisans |
|---|---|---|---|
| [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) | Hızlıdır, görseldeki yazılarda daha iyidir, verdiğiniz görseli değiştirebilir. İlk tercih | 8 GB | Apache 2.0 |
| [SDXL 1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) | Yaygın ve esnektir, görseldeki yazılarda zayıftır. Kendi modelinizi eğitebilirsiniz | 8 GB, eğitim için 12 GB | Open RAIL++-M |
| [FLUX.2 klein 4B Base](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) | FLUX ile kendi modelinizi eğitmek içindir, üretimde daha yavaştır | 12 GB | Apache 2.0 |

Yerel üretim NVIDIA kartlarla (GTX 900 ve sonrası), Windows 11'de ayrıca AMD Radeon RX 6000 ve sonrası ile Intel Arc kartlarla çalışır. Uygun kart yoksa ve Mac'te çok yavaştır; internet yolunu seçin.

**Kendi tarzınızı öğretmek:** 15-30 görsel ve bir ad verip **Eğit** derseniz model o kişiyi, ürünü veya çizim tarzını öğrenir.

## Güncelleme

Program, yeni sürüm çıkıp çıkmadığına açılışta ve altı saatte bir bu sayfadan bakar. Yeni sürüm varsa solda **Güncelleme al** düğmesi belirir. Bastığınızda bilgisayarınıza uygun dosya iner, doğrulanır ve kurulur. Windows'ta 1.19.2 veya sonrası kuruluysa çoğu zaman yalnızca değişen dosyalar iner; bu, tam kurulumdan çok daha küçüktür. Ayarlarınız, anahtarlarınız, sohbetleriniz ve skill'leriniz silinmez.

Her sürümde nelerin değiştiği [güncelleme notlarında](GUNCELLEME-NOTLARI.md) yazar.

## Sık sorulanlar

**Program ücretli mi?**
Program ücretsiz ve açık lisanslıdır (MIT). Yapay zekâ kullanımı, anahtarını girdiğiniz servisin kotasına ve ücretine bağlıdır.

**Anahtarım yoksa açılır mı?**
Program açılır, ama sohbet için bir model gerekir: Evren API anahtarı, [kendi ChatGPT, Gemini veya Copilot hesabınız](#evren-api-yerine-kendi-hesabınız), başka bir servisin anahtarı veya bilgisayarınıza indirdiğiniz bir model.

**İnternetsiz çalışır mı?**
Evren API için internet gerekir. Ollama ile bilgisayarınıza model indirirseniz sohbet internetsiz de çalışır; web araması gibi işler yine internet ister.

**Kod bilmem gerekir mi?**
Hayır. İsteğinizi günlük Türkçe ile yazmanız yeter.

**Windows veya Mac neden uyarı veriyor?**
Kurulum dosyaları ücretli geliştirici imzası taşımıyor. Dosyayı yalnızca bu sayfadan indirin.

**Telefonda çalışır mı?**
Hayır. Windows, Mac ve Ubuntu/Debian bilgisayarlarda çalışır.

**Bir sorun yaşarsam ne yapayım?**
Yanıtın altındaki **debug.md indir** bağlantısı, yapılan adımları ve hataları içeren bir rapor kaydeder. [Issues](../../issues) sayfasında sorunu anlatıp raporu ekleyin. Raporda dosya adlarınız geçebilir; eklemeden önce okuyun.

## Kaynak kodu

Programın kaynak kodu [kaynak](kaynak) klasöründedir.

| Klasör | İçinde ne var |
|---|---|
| `kaynak/extension` | Ajan, ekranlar, ayarlar ve bütün skill'ler (JavaScript ve Python) |
| `kaynak/paket` | Windows, Linux ve Mac kurulum dosyalarını üreten betikler |
| `kaynak/test` | Denemeler |

Nasıl derleneceği [kaynak/BENIOKU.md](kaynak/BENIOKU.md) dosyasının "Kaynaktan derlemek" bölümünde yazar.

## Katkı

Bu depoya yalnızca sahibi yazar. Skill önermek için [yukarıdaki adımları](#kendi-skillinizi-paylaşmak) izleyin, hata ve önerilerinizi [Issues](../../issues) sayfasına yazın. Kodu lisans koşullarıyla kendi hesabınıza kopyalayıp orada değiştirebilirsiniz.

## Lisanslar

NogAi Studio'nun kendi kodu ve bu proje için yazılan skill'ler [MIT lisansıyla](LICENSE) yayımlanır. Lisans metnini koruyarak ücretsiz kullanabilir, değiştirebilir ve dağıtabilirsiniz. Program garanti verilmeden sunulur.

MIT lisansı başkalarına ait parçaları kapsamaz, onlar kendi lisanslarında kalır:

- **[VSCodium](https://github.com/VSCodium/vscodium):** programın üzerine kurulduğu açık kaynak uygulama, MIT.
- **Uyarlanan skill'ler:** Kodla desen üret (algorithmic-art) (anthropics/skills), Afiş ve kapak tasarla (canvas-design) (anthropics/skills), Çekiliş (raffle-winner-picker) (ComposioHQ/awesome-claude-skills), Dosya düzenle (file-organizer) (ComposioHQ/awesome-claude-skills), Planımı sına (grill-me) (mattpocock/skills), İşi devret (handoff) (mattpocock/skills), HTML'den video (hyperframes) (heygen-com/hyperframes), Kurum içi duyuru ve rapor (internal-comms) (ComposioHQ/awesome-claude-skills), MCP sunucusu yaz (mcp-builder) (anthropics/skills), Özgeçmişi ilana uyarla (tailored-resume) (ComposioHQ/awesome-claude-skills), Kod inceleme (requesting-code-review) (obra/superpowers), Güvenlik sağlamlaştırma (security-and-hardening) (addyosmani/agent-skills), Sürüm notu yaz (changelog-generator) (ComposioHQ/awesome-claude-skills), Sistemli hata ayıklama (systematic-debugging) (obra/superpowers), Tarayıcı ajanı (browser-use) (browser-use), Konu öğret (teach) (mattpocock/skills), Önce test (test-driven-development) (obra/superpowers), Tema uygula (theme-factory) (anthropics/skills), Toplantı analizi (meeting-insights) (ComposioHQ/awesome-claude-skills), GitHub ve V2EX oku (Agent-Reach) (Panniantong/Agent-Reach), Uygulama inceleme (rea) (morluto/rea), Uzun görev planı (AutoGPT) (Significant-Gravitas/AutoGPT), Arayüz denetimi (web-design-guidelines) (vercel-labs/agent-skills), Site deneme (webapp-testing) (anthropics/skills). Apache 2.0 veya MIT lisanslıdır; metinleri her paketin içindeki `LICENSE.txt` ve `LISANSLAR.md` dosyalarındadır.
- **Kütüphaneler ve yazı tipleri:** kurulumla gelen Python kütüphaneleri, bazı skill'lerdeki JavaScript kütüphaneleri ve yazı tipleri. Lisansları kendi klasörlerindedir.
- **Anlamsal arama modeli:** [EmbeddingGemma](https://huggingface.co/onnx-community/embeddinggemma-300m-ONNX). Bu depoda ve kurulum dosyalarında yoktur, skill'i açarsanız Hugging Face'ten iner. MIT değil, [Gemma Kullanım Koşulları](https://ai.google.dev/gemma/terms) geçerlidir.
- **Kod haritası:** [Graphify](https://github.com/Graphify-Labs/graphify) 0.9.139'u kullanır (Apache 2.0, bir bölümü MIT); ilk kullanımda onayınızla PyPI'den iner. Paketin içindeki [vis-network](https://github.com/visjs/vis-network) 9.1.6 MIT veya Apache 2.0 lisanslıdır. Skill, Graphify Labs'in ürünü değildir.
- **İsteğe bağlı skill'lerin araçları:** [browser-use](https://github.com/browser-use/browser-use) (MIT), [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache 2.0) ve [rea](https://github.com/morluto/rea) (MIT) bu depoda ve kurulum dosyalarında yoktur; kutuyu işaretleyince kendi kaynaklarından iner.
- **AutoGPT:** Uzun görev planı yalnızca MIT lisanslı `classic` bölümünden uyarlandı. PolyForm Shield lisanslı `autogpt_platform` klasöründen hiçbir şey alınmadı.
- **Öteki yapay zekâ modelleri:** sonradan indirdiğiniz veya internette kullandığınız modellerin lisansı kendi sayfalarında yazar.

Dağıtırken bu lisans dosyalarını silmeyin.

NogAi Studio bağımsız bir projedir, EVREN platformunun resmî uygulaması değildir.
