'use strict';
// Antigravity -> NogAi Studio Tam Kontrol MCP Köprüsü.
// 127.0.0.1 üzerinde tek kullanımlık 256-bit Bearer belirteçli yerel sunucu açar.
// Sohbet, ajan, onaylar, Turbo, tüm skill'ler, model/API ayarları, projeler, güncellemeler,
// ekran araçları (Literatür, Veri Analizi, Makale, RAG, Görsel) ve canlı JS/VS Code API
// çalıştırma yeteneklerini tek bir MCP protokolü üzerinden güvenli biçimde sunar.
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { Ajan, hafizaAd } = require('./ajan');
const { mcpSunucu } = require('./yerel');
const turbo = require('./turbo');
const debug = require('./debug');
const llm = require('./llm');
const modeller = require('./modeller');
const yonlendir = require('./yonlendir');

const BEKLE_VARSAYILAN = 55000;
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

const nesne = (properties = {}, required = []) => ({ type: 'object', properties, ...(required.length ? { required } : {}) });
const s = (description, ek = {}) => ({ type: 'string', description, ...ek });
const n = (description, ek = {}) => ({ type: 'integer', description, ...ek });
const num = (description, ek = {}) => ({ type: 'number', description, ...ek });
const b = (description) => ({ type: 'boolean', description });
const dizi = (items, description = '') => ({ type: 'array', items, ...(description ? { description } : {}) });
const aracTanim = (name, description, parameters, okur = false) => ({
  type: 'function',
  function: {
    name,
    description,
    parameters,
    annotations: okur
      ? { readOnlyHint: true, openWorldHint: false }
      : { readOnlyHint: false, destructiveHint: false },
  },
});

const jsonCikti = (veri) => (typeof veri === 'string' ? veri : JSON.stringify(veri, null, 2));

const sureli = (soz, ms) => {
  let saat;
  const asim = Symbol('asim');
  return Promise.race([
    soz,
    new Promise((r) => { saat = setTimeout(r, ms, asim); }),
  ]).finally(() => clearTimeout(saat)).then((v) => ({ asim: v === asim, deger: v }));
};

const canliPid = (pid) => {
  if (!pid || typeof pid !== 'number') return false;
  try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; }
};

/** Antigravity'ye sunulan tam kontrol MCP araç şemaları (canlı ve çevrimdışı ortak tanım). */
const ARAC_SEMALARI = [
  aracTanim(
    'nogai_durum',
    "NogAi Studio'nun anlık tam durumunu döndürür: kurulu sürüm, canlı bağlantı, açık proje klasörü, aktif sohbet, meşguliyet, bekleyen onaylar, seçili sağlayıcı/model, Turbo, açık skill sayısı, RAG, görsel motoru, telefon P2P ve güncelleme bilgisi.",
    nesne({ ayrinti: b("True ise açık skill'lerin ve son sohbetlerin tam listesini de ekler") }),
    true
  ),
  aracTanim(
    'nogai_uygulama_yonet',
    "NogAi Studio masaüstü uygulamasının yaşam döngüsünü ve pencere görünümünü yönetir: kapalıysa başlatır, pencereyi yeniden yükler, odaklar, belirli bir ayar/araç sayfasını açar, kurulu sürümü kaynaktan yamalar veya uygulamayı kapatır.",
    nesne({
      eylem: s('Yapılacak işlem', { enum: ['baslat', 'yeniden_yukle', 'odakla', 'ajan_ekrani', 'ayarlar_ac', 'terminal_ac', 'dosya_ac', 'kurulu_yamala', 'kapat'] }),
      klasor: s("eylem='baslat' için açılacak çalışma klasörü (isteğe bağlı)"),
      bolum: s("eylem='ayarlar_ac' için ayar sekmesi (model, modeller, gorsel, telefon, depo, skiller, masaustu, antigravity, belgeler, ajan, kilavuz, guncelleme)"),
      yol: s("eylem='dosya_ac' için açılacak dosya yolu"),
      dis: b("eylem='dosya_ac' için işletim sisteminin varsayılan programıyla aç"),
      bekle_sn: n("eylem='baslat' için canlı MCP köprüsünün hazır olmasını bekleme süresi (varsayılan 25 sn)"),
    }, ['eylem'])
  ),
  aracTanim(
    'nogai_guncelleme',
    "NogAi Studio uygulama ve skill güncellemelerini denetler, artımlı/tam güncellemeyi uygular, GitHub skill paketlerini günceller veya NogAi kaynak deposunda yeni sürüm paketlerini (NogAiStudio-Fark, uygulama.json, katalog.json) üretir.",
    nesne({
      eylem: s('Güncelleme işlemi', { enum: ['denetle', 'uygula', 'skilleri_guncelle', 'skill_paket_kur', 'surum_paketle'] }),
      skill_id: s("eylem='skill_paket_kur' için katalogdan kurulacak skill kimliği"),
      yeniden_yukle: b("eylem='uygula' sonrası pencere otomatik yenilensin mi (varsayılan true)"),
    }, ['eylem'])
  ),
  aracTanim(
    'nogai_sohbet_listele',
    "NogAi Studio'daki tüm sohbet oturumlarını listeler veya metin/başlık/klasöre göre arar.",
    nesne({
      arama: s('Başlık veya mesaj içeriğinde aranacak metin (isteğe bağlı)'),
      klasor: s('Yalnızca bu proje klasörüne ait sohbetleri filtrele (isteğe bağlı)'),
      adet: n('Döndürülecek en çok sohbet sayısı (varsayılan 30, en çok 200)'),
      bas: n('Sayfalama başlangıç sırası (varsayılan 0)'),
    }),
    true
  ),
  aracTanim(
    'nogai_sohbet_oku',
    "Belirtilen (veya şu an açık olan) NogAi sohbetinin mesajlarını, ajan düşüncelerini, araç çağrılarını, plan adımlarını, kod farklarını ve bekleyen onay kartlarını okur.",
    nesne({
      id: s('Sohbet kimliği (boş bırakılırsa aktif sohbet okunur)'),
      markdown: b('True ise sohbeti okunabilir Markdown raporu olarak döndürür'),
      son_kac_oge: n('Yalnızca son N öğeyi getir (varsayılan 50, tümü için 0)'),
    }),
    true
  ),
  aracTanim(
    'nogai_sohbet_gonder',
    "NogAi Studio ajanına yeni mesaj/görev gönderir ve isteğe bağlı olarak tamamlanana (veya onay isteyene) kadar bekler. Yeni sohbet açabilir, dosya ekleyebilir, o tur için model/kip/Turbo seçebilir ve onayları otomatik geçebilir.",
    nesne({
      metin: s('NogAi ajanına gönderilecek mesaj veya görev yönergesi'),
      ekler: dizi({ type: 'string' }, 'Sohbete eklenecek dosyaların tam veya çalışma klasörüne göre yolları'),
      yeni_sohbet: b('Göndermeden önce yeni boş sohbet aç'),
      sohbet_id: s('Mesaj gönderilecek mevcut sohbet kimliği (isteğe bağlı)'),
      turbo: b('Göndermeden önce Turbo kipini aç/kapat (isteğe bağlı)'),
      kip: s('Çalışma biçimi (isteğe bağlı)', { enum: ['planlama', 'onayli', 'hizli'] }),
      calisma: s('Çalışma alanı türü (isteğe bağlı)', { enum: ['akademik', 'kod'] }),
      model: s('Bu istek için geçilecek model adı (isteğe bağlı)'),
      otomatik_onayla: b('Bu tur boyunca çıkan onay kartlarını takılmadan otomatik onayla (varsayılan: Antigravity izin kipine uyar)'),
      otomatik_baslat: b('NogAi Studio kapalıysa otomatik başlatıp mesajı gönder (varsayılan true)'),
      bekle: b('Yanıt tamamlanana veya onay bekleyene dek bekle (varsayılan true)'),
      bekleme_sn: n('En çok bekleme süresi, saniye (varsayılan 120; aşılırsa ajan arkada çalışmaya devam eder)'),
    }, ['metin'])
  ),
  aracTanim(
    'nogai_sohbet_yonet',
    "NogAi sohbetlerini yönetir: yeni sohbet açar, başka sohbete geçer, çalışan ajanı durdurur, sohbeti yeniden adlandırır/siler, tek bir dosya farkını veya tüm Turbo turunu geri alır, mesaj kutusuna taslak yazar veya debug raporunu okur.",
    nesne({
      eylem: s('Sohbet işlemi', { enum: ['yeni', 'ac', 'durdur', 'adlandir', 'sil', 'fark_oku', 'fark_geri_al', 'turbo_geri_al', 'taslak_yaz', 'debug_oku'] }),
      id: s('Sohbet kimliği, fark kimliği (fark_id), Turbo yedek kimliği (turbo_id) veya debug kimliği'),
      baslik: s("eylem='adlandir' için yeni sohbet başlığı"),
      metin: s("eylem='taslak_yaz' için sohbet kutusuna yazılacak taslak metin"),
    }, ['eylem'])
  ),
  aracTanim(
    'nogai_onay_yonet',
    "NogAi Studio'da bekleyen kullanıcı onay kartlarını listeler, kodla onaylar/reddeder veya Turbo modunu diyalog takılmadan açıp kapatır.",
    nesne({
      eylem: s('Onay veya Turbo işlemi', { enum: ['listele', 'yanitla', 'turbo'] }),
      id: s("eylem='yanitla' için onay kimliği (tüm bekleyen onayları yanıtlamak için 'hepsi')"),
      izin: b("eylem='yanitla' için true=izin ver, false=reddet"),
      hep: b("eylem='yanitla' için bu sohbette aynı hedefe hep izin ver"),
      not: s("eylem='yanitla' için ajana iletilecek ek açıklama/düzeltme notu"),
      acik: b("eylem='turbo' için Turbo modu açık (true) veya kapalı (false)"),
    }, ['eylem'])
  ),
  aracTanim(
    'nogai_proje_yonet',
    "NogAi Studio'daki çalışma klasörlerini (projeleri), proje hafızasını (NOGAI.md), proje gereksinimlerini ve ajan ekranı sayfalarını (Literatür, Kaynakça, Makale, Veri Analizi, Dosyalar, Proje) yönetir.",
    nesne({
      eylem: s('Proje işlemi', { enum: ['listele', 'ac', 'hafiza_oku', 'hafiza_yaz', 'gereksinim', 'dosyalar', 'ekran_cagir'] }),
      klasor: s("eylem='ac' için açılacak klasörün tam yolu"),
      pencere_yenile: b("eylem='ac' için VS Code penceresini o klasörle yeniden aç (varsayılan true)"),
      icerik: s("eylem='hafiza_yaz' için NOGAI.md içeriği"),
      ekle: b("eylem='hafiza_yaz' için mevcut NOGAI.md sonuna madde olarak ekle"),
      yol: s("eylem='dosyalar' için alt klasör yolu"),
      yontem: s("eylem='ekran_cagir' için ekran.js YONTEM adı (ör. literatur, ara, kaynakca, veriDosyalari, veriTani, veriIsle, makale, makaleIsle, paketTara)"),
      veri: nesne({}, []),
    }, ['eylem'])
  ),
  aracTanim(
    'nogai_arac_calistir',
    "NogAi Studio'nun herhangi bir yerleşik ajan aracını (dosya_oku, dosya_yaz, dosya_duzenle, komut_calistir, belge_ara, depo_gonder, gorsel_uret_yerel, is_bolustur vb.) veya kurulu 55+ skill'in herhangi bir aracını doğrudan çalıştırır.",
    nesne({
      arac: s("Çalıştırılacak yerleşik araç veya skill aracı adı (ör. 'dosya_listele', 'komut_calistir', 'word_yaz', 'slayt_olustur', 'akademik_ara'). Tüm listeyi görmek için 'ara_listele' verin."),
      girdi: nesne({}, []),
      klasor: s('Aracın çalışacağı proje klasörü (boşsa NogAi Studio açık klasörü kullanılır)'),
      otomatik_baslat: b('NogAi Studio kapalıysa otomatik başlatıp aracı çalıştır (varsayılan true)'),
      bekleme_sn: n('Aracın tamamlanmasını bekleme süresi, saniye (varsayılan 55; uzarsa is_no döner)'),
    }, ['arac'])
  ),
  aracTanim(
    'nogai_skill_yonet',
    "NogAi Studio'daki tüm hazır ve özel skill'leri yönetir: listeler, yönerge ve araç şemalarını okur, etkinleştirir/kapatır, isteğe bağlı skill'i indirip hazırlar, Python kütüphanelerini kurar, skill ayarlarını/anahtarlarını yazar, sıfırdan yeni Python skill'i oluşturur, içe aktarır, .evrenskill olarak paketler veya siler.",
    nesne({
      eylem: s('Skill işlemi', { enum: ['listele', 'oku', 'etkinlestir', 'kapat', 'hazirla', 'kutuphane_kur', 'ayar_yaz', 'olustur', 'ice_aktar', 'paketle', 'sil', 'yenile'] }),
      id: s('Skill kimliği (ör. akademik-arama, veri-analizi, blender-modeli)'),
      dosya: s("eylem='oku' için skill içindeki belirli bir dosya (ör. scripts/word.py)"),
      ayar_ad: s("eylem='ayar_yaz' için ayar veya gizli anahtar adı"),
      ayar_deger: s("eylem='ayar_yaz' için yeni değer"),
      baslik: s("eylem='olustur' için skill görünen adı"),
      aciklama: s("eylem='olustur' için modelin skill'i ne zaman seçeceğini anlatan açıklama"),
      kod: s("eylem='olustur' için tip notasyonlu Python kodu"),
      yonerge: s("eylem='olustur' için SKILL.md kullanım yönergesi"),
      gereksinimler: dizi({ type: 'string' }, "eylem='olustur' için gereken pip paketleri"),
      kaynak: s("eylem='ice_aktar' için .evrenskill/.zip yolu, klasör yolu veya GitHub https adresi"),
      hedef: s("eylem='paketle' için kaydedilecek .evrenskill dosya yolu"),
    }, ['eylem'])
  ),
  aracTanim(
    'nogai_ayar_ve_model',
    "NogAi Studio'nun tüm ayarlarını, sağlayıcılarını (Evren, OpenAI, Gemini, Claude, Ollama, Antigravity CLI, Codex, Copilot, OmniRoute, özel API), aktif modelini, çalışma/onay kiplerini, RAG ve görsel motoru ayarlarını okur veya değiştirir.",
    nesne({
      eylem: s('Ayar/model işlemi', { enum: ['oku', 'yaz', 'baglanti_dene', 'modelleri_getir', 'saglayici_ekle', 'saglayici_sil', 'ozel_model_olustur', 'ollama_durum'] }),
      saglayici: s('Seçilecek veya düzenlenecek sağlayıcı kimliği (ör. evren, openai, gemini, anthropic, ollama, agy-yerel, codex-yerel, copilot-yerel, omniroute)'),
      model: s('Seçilecek model adı (veya otomatik)'),
      base_url: s('Sağlayıcı API adresi (isteğe bağlı)'),
      api_anahtari: s('İşletim sistemi kasasına kaydedilecek API anahtarı (boş metin verilirse siler)'),
      gorsel_okur: b('Seçili model görsel okuyabiliyor mu'),
      yer: s('Ana çalışma yeri', { enum: ['api', 'yerel'] }),
      kip: s('Planlama kipi', { enum: ['planlama', 'onayli', 'hizli'] }),
      calisma: s('Çalışma kipi', { enum: ['akademik', 'kod'] }),
      onay_kipi: s('Dosya değişiklik onayı', { enum: ['sor', 'duzenlemeler'] }),
      sicaklik: num('Model sıcaklığı (0 - 2)'),
      en_cok_adim: n('Bir turda en çok ajan adımı (1 - 500)'),
      cikti_klasoru: s('Üretilen dosyaların klasörü'),
      gunluk_sinir: n('Günlük ana model token sınırı (0 = sınırsız)'),
      yerel_baglam: n('Yerel model bağlam boyu (12288, 16384, 32768, 65536)'),
      yerel_disari: b("Yereldeyken ek işler API'ye çıkabilsin mi"),
      tema: s('Uygulama teması', { enum: ['koyu', 'acik', 'sistem'] }),
      rag_motor: s('Belge arama motoru', { enum: ['kapali', 'basit', 'raganything'] }),
      ekip_acik: b('Modellerin iş bölümü açık mı'),
      ad: s("eylem='saglayici_ekle' veya 'ozel_model_olustur' için ad"),
      yonerge: s("eylem='ozel_model_olustur' için kalıcı sistem yönergesi"),
    }, ['eylem'])
  ),
  aracTanim(
    'nogai_kod_calistir',
    "NogAi Studio'nun canlı Extension Host ortamında doğrudan JavaScript/VS Code API kodu çalıştırır, herhangi bir VS Code komutunu tetikler veya iç panel/ekran RPC yöntemlerini çağırır. Tam ve sınırsız kod kontrolü sağlar.",
    nesne({
      tur: s('Çalıştırma türü', { enum: ['js', 'vscode_komut', 'panel_yontem', 'ekran_yontem'] }),
      kod: s("tur='js' için async fonksiyon gövdesi. Erişilebilir değişkenler: o, vscode, sohbet, ayarlar, skiller, rag, gorsel, depolar, site, telefon, antigravity, panel, duzen, Ajan, fs, path, os, parametreler. Sonucu 'return ...' ile döndürün."),
      komut: s("tur='vscode_komut' için VS Code komut kimliği (ör. 'evren.yeniSohbet', 'workbench.action.reloadWindow')"),
      argumanlar: dizi({}, "tur='vscode_komut' için komut argümanları"),
      yontem: s("tur='panel_yontem' veya 'ekran_yontem' için yöntem adı"),
      parametreler: nesne({}, []),
      otomatik_baslat: b('NogAi Studio kapalıysa otomatik başlatıp kodu çalıştır (varsayılan true)'),
    }, ['tur'])
  ),
  aracTanim(
    'nogai_is_durumu',
    "Uzun süren ve is_no döndüren arka plan NogAi araç/sohbet işleminin güncel durumunu veya tamamlanan sonucunu alır.",
    nesne({
      is_no: s('Önceki çağrının döndürdüğü iş numarası'),
      bekleme_sn: n('Sonuç hazır değilse beklenecek saniye (varsayılan 45)'),
    }, ['is_no']),
    true
  ),
];

class AntigravityKontrol {
  /**
   * @param o             extension.js ana bağlam nesnesi
   * @param ek.dosya      aktif bağlantı bilgisinin yazıldığı JSON dosyası
   * @param ek.oturumDosya çoklu pencere kayıt dosyası
   * @param ek.vscode     vscode modülü (birim testlerinde sahte verilebilir)
   * @param ek.sor        onayKipi === 'sor' iken kullanıcıdan onay isteyen işlev
   * @param ek.degisti    ayar paneline durum bildiren işlev
   */
  constructor(o, ek = {}) {
    this.o = o;
    this.vscode = ek.vscode || null;
    this.dosya = ek.dosya || path.join(o.depo, 'antigravity-mcp.json');
    this.oturumDosya = ek.oturumDosya || path.join(o.depo, 'antigravity-oturumlar.json');
    this.sor = ek.sor || (async () => ({ izin: true }));
    this.degisti = ek.degisti || (() => {});
    this.sunucu = null;
    this.basliyor = false;
    this.son = 0;
    this.gunluk = [];
    this.isler = new Map();
    this.sayac = 0;
    this.otomatikOnayTur = false;
  }

  get ayar() {
    return { acik: true, onayKipi: 'otomatik', kodCalistir: true, ...(this.o.ayarlar?.v?.antigravity || {}) };
  }

  get acik() {
    return !!this.sunucu;
  }

  ayarYaz(yama) {
    const yeni = { ...this.ayar, ...yama };
    this.o.ayarlar.kaydet({ antigravity: yeni });
    this.degisti();
    return yeni;
  }

  async baslat() {
    if (this.sunucu || this.basliyor) return this.baglantiBilgisi();
    this.basliyor = true;
    try {
      this.kes = new AbortController();
      this.sira = Promise.resolve();
      this.sunucu = await mcpSunucu(
        () => ARAC_SEMALARI,
        (ad, args) => this.cagir(ad, args),
        {
          ad: 'nogai-kontrol',
          istek: (m) => {
            if (m.method === 'tools/call') {
              this.son = Date.now();
              this.degisti();
            }
          },
        }
      );
      this.kayitYaz();
      this.degisti();
      return this.baglantiBilgisi();
    } finally {
      this.basliyor = false;
    }
  }

  baglantiBilgisi() {
    if (!this.sunucu) return null;
    const m = /:(\d+)\/mcp$/.exec(this.sunucu.adres);
    return {
      adres: this.sunucu.adres,
      port: m ? Number(m[1]) : 0,
      belirtec: this.sunucu.belirtec,
      pid: process.pid,
      surum: this.o.context?.extension?.packageJSON?.version || '1.20.2',
      kok: this.o.kok(),
      depo: this.o.depo,
      zaman: Date.now(),
    };
  }

  kayitYaz() {
    const bilgi = this.baglantiBilgisi();
    if (!bilgi) return;
    fs.mkdirSync(path.dirname(this.dosya), { recursive: true });
    const gecici = `${this.dosya}.${process.pid}.tmp`;
    fs.writeFileSync(gecici, JSON.stringify(bilgi, null, 2), { mode: 0o600 });
    fs.renameSync(gecici, this.dosya);
    // Çoklu pencere listesini güncelle (kapanmış PID'leri temizle)
    let liste = [];
    try { liste = JSON.parse(fs.readFileSync(this.oturumDosya, 'utf8')); } catch { liste = []; }
    liste = (Array.isArray(liste) ? liste : []).filter((x) => x && x.pid !== process.pid && canliPid(x.pid));
    liste.unshift(bilgi);
    const gecici2 = `${this.oturumDosya}.${process.pid}.tmp`;
    fs.writeFileSync(gecici2, JSON.stringify(liste.slice(0, 10), null, 2), { mode: 0o600 });
    fs.renameSync(gecici2, this.oturumDosya);
  }

  durdur() {
    if (!this.sunucu) return;
    const belirtec = this.sunucu.belirtec;
    this.kes?.abort();
    this.sunucu.kapat();
    this.sunucu = null;
    this.isler.clear();
    try {
      const mevcut = JSON.parse(fs.readFileSync(this.dosya, 'utf8'));
      if (mevcut.belirtec === belirtec) fs.rmSync(this.dosya, { force: true });
    } catch { /* zaten yok */ }
    try {
      const kalan = JSON.parse(fs.readFileSync(this.oturumDosya, 'utf8')).filter((x) => x && x.belirtec !== belirtec && canliPid(x.pid));
      if (kalan.length) {
        fs.writeFileSync(this.oturumDosya, JSON.stringify(kalan, null, 2), { mode: 0o600 });
        if (!fs.existsSync(this.dosya)) fs.writeFileSync(this.dosya, JSON.stringify(kalan[0], null, 2), { mode: 0o600 });
      } else {
        fs.rmSync(this.oturumDosya, { force: true });
      }
    } catch { /* yoksay */ }
    this.degisti();
  }

  gunlukEkle(ad, ozet, durum = 'suruyor') {
    const k = { zaman: Date.now(), ad, ozet: String(ozet || '').slice(0, 140), durum };
    this.gunluk.unshift(k);
    if (this.gunluk.length > 40) this.gunluk.length = 40;
    this.degisti();
    return k;
  }

  aracPlanla(etiket, ozet, islev, bekleMs = BEKLE_VARSAYILAN) {
    const no = String(++this.sayac);
    const kayit = this.gunlukEkle(etiket, ozet, 'suruyor');
    const is = { no, kayit, bitti: false, onay: false };
    is.soz = Promise.resolve().then(islev).then(
      (sonuc) => { is.bitti = true; kayit.durum = 'bitti'; this.degisti(); return sonuc; },
      (hata) => { is.bitti = true; kayit.durum = 'hata'; kayit.ozet = `${kayit.ozet ? kayit.ozet + ' · ' : ''}${hata.message}`.slice(0, 140); this.degisti(); throw hata; }
    );
    this.isler.set(no, is);
    for (const [k, v] of this.isler) if (this.isler.size > 60 && v.bitti) this.isler.delete(k);
    return this.isBekle(is, bekleMs);
  }

  async isBekle(is, bekleMs) {
    const r = await sureli(is.soz, Math.max(500, bekleMs));
    if (!r.asim) {
      this.isler.delete(is.no);
      return jsonCikti(r.deger);
    }
    return jsonCikti({
      durum: 'suruyor',
      is_no: is.no,
      onay_bekliyor: !!is.onay,
      aciklama: is.onay
        ? `İşlem NogAi Studio penceresinde onay bekliyor (is_no: ${is.no}). Sonucu almak için nogai_is_durumu çağırın.`
        : `İşlem arka planda sürüyor (is_no: ${is.no}). Sonucu almak için nogai_is_durumu aracını çağırın.`,
    });
  }

  async cagir(ad, a = {}) {
    switch (ad) {
      case 'nogai_durum': {
        const k = this.gunlukEkle(ad, a.ayrinti ? 'ayrıntılı' : 'özet', 'bitti');
        void k;
        return jsonCikti(await this.durumOku(!!a.ayrinti));
      }
      case 'nogai_is_durumu': {
        const is = this.isler.get(String(a.is_no || ''));
        if (!is) throw new Error(`'${a.is_no}' numaralı bekleyen bir iş bulunamadı (tamamlanmış veya süresi geçmiş olabilir).`);
        const sn = Math.min(300, Math.max(1, Number(a.bekleme_sn) || 45));
        return this.isBekle(is, sn * 1000);
      }
      case 'nogai_uygulama_yonet': return jsonCikti(await this.uygulamaYonet(a));
      case 'nogai_guncelleme': return this.aracPlanla(ad, a.eylem, () => this.guncellemeYonet(a), 120000);
      case 'nogai_sohbet_listele': return jsonCikti(this.sohbetListele(a));
      case 'nogai_sohbet_oku': return jsonCikti(this.sohbetOku(a));
      case 'nogai_sohbet_gonder': return jsonCikti(await this.sohbetGonder(a));
      case 'nogai_sohbet_yonet': return jsonCikti(await this.sohbetYonet(a));
      case 'nogai_onay_yonet': return jsonCikti(await this.onayYonet(a));
      case 'nogai_proje_yonet': return this.aracPlanla(ad, `${a.eylem}${a.yontem ? ':' + a.yontem : ''}`, () => this.projeYonet(a), 90000);
      case 'nogai_arac_calistir': return this.aracCalistir(a);
      case 'nogai_skill_yonet': return this.aracPlanla(ad, `${a.eylem}${a.id ? ':' + a.id : ''}`, () => this.skillYonet(a), 120000);
      case 'nogai_ayar_ve_model': return this.aracPlanla(ad, `${a.eylem}${a.saglayici ? ':' + a.saglayici : ''}`, () => this.ayarVeModel(a), 90000);
      case 'nogai_kod_calistir': return this.aracPlanla(ad, `${a.tur}${a.komut || a.yontem ? ':' + (a.komut || a.yontem) : ''}`, () => this.kodCalistir(a), 90000);
      default:
        throw new Error(`Bilinmeyen MCP aracı: ${ad}`);
    }
  }

  // ------------------------------------------------------------------ 1. Durum & Yaşam Döngüsü
  bekleyenOnaylar() {
    const sohbet = this.o.sohbet;
    if (!sohbet) return [];
    const kartlar = new Map();
    for (const oge of sohbet.s?.ogeler || []) {
      if (oge?.onay?.id && sohbet.onaylar.has(oge.onay.id)) {
        kartlar.set(oge.onay.id, {
          id: oge.onay.id,
          baslik: oge.onay.baslik || oge.ad || 'Onay bekliyor',
          ayrinti: String(oge.onay.ayrinti || '').slice(0, 2000),
          fark_id: oge.farkId || '',
        });
      }
    }
    for (const [id, x] of sohbet.onaylar.entries()) {
      if (!kartlar.has(id)) kartlar.set(id, { id, risk: x.risk || '', baslik: 'Onay bekliyor' });
    }
    return [...kartlar.values()];
  }

  async durumOku(ayrinti = false) {
    const { ayarlar, sohbet, skiller, rag, gorsel, site, telefon } = this.o;
    const sag = ayarlar.saglayici();
    const s = sohbet?.s;
    const etkinSkiller = skiller.etkinler();
    const d = {
      bagli: true,
      kip: 'canli',
      pid: process.pid,
      surum: this.o.context?.extension?.packageJSON?.version || '1.20.2',
      guvenli_klasor: this.vscode ? !!this.vscode.workspace.isTrusted : true,
      calisma_klasoru: this.o.kok(),
      cikti_klasoru: this.o.ciktiKlasoru ? this.o.ciktiKlasoru() : path.join(this.o.kok(), ayarlar.v.ciktiKlasoru || 'ciktilar'),
      depo_klasoru: this.o.depo,
      antigravity_ayar: this.ayar,
      ajan: {
        hazir: await ayarlar.hazirMi().catch(() => false),
        yer: ayarlar.yerelde ? 'yerel' : 'api',
        saglayici_id: sag.id,
        saglayici_ad: sag.ad,
        model: sag.model,
        kip: ayarlar.v.kip,
        calisma: ayarlar.v.calisma,
        onay_kipi: ayarlar.v.onayKipi,
        turbo: !!sohbet?.turbo,
        sicaklik: ayarlar.v.sicaklik,
        en_cok_adim: ayarlar.v.enCokAdim,
        bugun_ana_token: ayarlar.bugunAna(),
        gunluk_sinir: ayarlar.v.gunlukSinir,
      },
      aktif_sohbet: s ? {
        id: s.id,
        baslik: s.baslik || '(Yeni sohbet)',
        kok: s.kok || this.o.kok(),
        mesgul: !!sohbet?.kesici,
        kuyruk_sayisi: sohbet?.kuyruk?.length || 0,
        oge_sayisi: s.ogeler?.length || 0,
        plan: s.plan || [],
        bekleyen_onaylar: this.bekleyenOnaylar(),
      } : null,
      skiller: {
        toplam: skiller.liste.length,
        etkin_sayisi: etkinSkiller.length,
        ...(ayrinti ? { etkinler: etkinSkiller.map((x) => ({ id: x.id, baslik: x.baslik, surum: x.surum, araclar: x.araclar.map((a) => a.ad) })) } : {}),
      },
      rag: { motor: rag?.motor || ayarlar.v.rag?.motor || 'kapali' },
      gorsel: gorsel ? { yer: gorsel.yer, is_suruyor: !!gorsel.is } : null,
      telefon: telefon?.ozet?.() || { esli: false, bagli: false },
      guncelleme: {
        yeni_surum: site?.uygulama?.surum || '',
        artimli_hazir: !!site?.uygulama?.fark,
        yeni_skill_sayisi: (site?.yenilik?.yeni?.length || 0) + (site?.yenilik?.guncelle?.length || 0),
      },
      ...(ayrinti && sohbet ? { son_sohbetler: sohbet.liste().slice(0, 20), projeler: sohbet.projeListe() } : {}),
    };
    return d;
  }

  async uygulamaYonet(a) {
    const k = this.gunlukEkle('nogai_uygulama_yonet', a.eylem, 'bitti');
    void k;
    const vs = this.vscode;
    switch (a.eylem) {
      case 'baslat':
        if (a.klasor && fs.existsSync(a.klasor) && path.resolve(a.klasor).toLowerCase() !== path.resolve(this.o.kok()).toLowerCase()) {
          await this.o.sohbet?.projeAc(path.resolve(a.klasor));
          return { tamam: true, mesaj: `NogAi Studio zaten açık; çalışma klasörü '${a.klasor}' olarak değiştiriliyor.` };
        }
        this.o.sohbet?.yoneticiAc();
        return { tamam: true, mesaj: 'NogAi Studio zaten açık ve canlı MCP köprüsü bağlı.', pid: process.pid, klasor: this.o.kok() };
      case 'yeniden_yukle':
        if (vs) setTimeout(() => vs.commands.executeCommand('workbench.action.reloadWindow'), 150);
        return { tamam: true, mesaj: 'NogAi Studio penceresi yeniden yükleniyor.' };
      case 'odakla':
      case 'ajan_ekrani':
        await this.o.duzen?.ajan();
        return { tamam: true, mesaj: 'Ajan ekranı odaklandı.' };
      case 'ayarlar_ac':
        this.o.panel?.goster(a.bolum || 'antigravity');
        return { tamam: true, mesaj: `Ayarlar (${a.bolum || 'antigravity'}) açıldı.` };
      case 'terminal_ac':
        await this.o.duzen?.terminal();
        return { tamam: true, mesaj: 'Terminal bölmesi odaklandı.' };
      case 'dosya_ac':
        if (!a.yol) throw new Error("'yol' parametresi gerekli.");
        await this.o.sohbet?.dosyaAc(String(a.yol), !!a.dis);
        return { tamam: true, mesaj: `Dosya açıldı: ${a.yol}` };
      case 'kapat':
        if (vs) setTimeout(() => vs.commands.executeCommand('workbench.action.quit'), 150);
        return { tamam: true, mesaj: 'NogAi Studio kapatılıyor.' };
      default:
        throw new Error(`Bu işlem ('${a.eylem}') bağımsız MCP sunucusu üzerinden yürütülür.`);
    }
  }

  // ------------------------------------------------------------------ 2. Güncelleme
  async guncellemeYonet(a) {
    const { site, skiller, sohbet, panel } = this.o;
    if (!site) throw new Error('Güncelleme modülü yüklü değil.');
    switch (a.eylem) {
      case 'denetle': {
        const durum = await site.denetle();
        const yenilik = await site.skillYenilik(skiller.liste);
        sohbet?.durumGonder();
        return {
          durum,
          kurulu_surum: this.o.context?.extension?.packageJSON?.version || site.surum,
          yeni_uygulama: site.uygulama || null,
          yeni_skiller: yenilik.yeni,
          guncel_skiller: yenilik.guncelle,
        };
      }
      case 'uygula': {
        if (!site.uygulama) await site.denetle();
        const u = site.uygulama;
        if (!u) return { tamam: true, guncel: true, mesaj: 'NogAi Studio zaten en güncel sürümde.' };
        if (u.fark) {
          const res = await site.artimliGuncelle(null, this.kes.signal);
          if (res?.artimli) {
            if (a.yeniden_yukle !== false && this.vscode) {
              setTimeout(() => this.vscode.commands.executeCommand('workbench.action.reloadWindow'), 400);
            }
            return { tamam: true, artimli: true, surum: u.surum, degisen: res.degisen, atlanan: res.atlanan, silinen: res.silinen };
          }
        }
        const f = await site.guncellemeIndir(null, this.kes.signal);
        await site.kur(f);
        if (this.vscode) setTimeout(() => this.vscode.commands.executeCommand('workbench.action.quit'), 300);
        return { tamam: true, artimli: false, surum: u.surum, mesaj: 'Kurulum başlatıldı; uygulama yeniden açılacak.' };
      }
      case 'skill_paket_kur': {
        if (!a.skill_id) throw new Error("'skill_id' gerekli.");
        await panel.cagir('paketKur', { id: String(a.skill_id) });
        return { tamam: true, skill_id: a.skill_id, surum: skiller.bul(a.skill_id).surum };
      }
      case 'skilleri_guncelle': {
        const mesaj = await panel.cagir('paketHepsi');
        return { tamam: true, mesaj };
      }
      default:
        throw new Error(`Desteklenmeyen güncelleme işlemi: ${a.eylem}`);
    }
  }

  // ------------------------------------------------------------------ 3. Sohbet, Onay & Turbo
  sohbetListele(a = {}) {
    this.gunlukEkle('nogai_sohbet_listele', a.arama || 'liste', 'bitti');
    const sohbet = this.o.sohbet;
    if (!sohbet) throw new Error('Sohbet modülü hazır değil.');
    sohbet.liste();
    const q = String(a.arama || '').trim().toLocaleLowerCase('tr');
    const kl = a.klasor ? path.resolve(String(a.klasor)).toLowerCase() : '';
    const tum = (sohbet.ozet || []).filter((x) => {
      if (kl && String(x.kok || '').toLowerCase() !== kl) return false;
      if (q && !(x.baslik?.toLocaleLowerCase('tr').includes(q) || x.ara?.includes(q))) return false;
      return true;
    });
    const bas = Math.max(0, Number(a.bas) || 0);
    const adet = Math.min(200, Math.max(1, Number(a.adet) || 30));
    return {
      toplam: tum.length,
      aktif_id: sohbet.s?.id || '',
      mesgul: !!sohbet.kesici,
      sonraki: bas + adet < tum.length ? bas + adet : null,
      sohbetler: tum.slice(bas, bas + adet).map(({ ara, ...x }) => ({
        ...x,
        aktif: x.id === sohbet.s?.id,
        calisiyor: !!sohbet.kesici && x.id === sohbet.s?.id,
      })),
    };
  }

  sohbetOku(a = {}) {
    this.gunlukEkle('nogai_sohbet_oku', a.id || 'aktif', 'bitti');
    const sohbet = this.o.sohbet;
    if (!sohbet) throw new Error('Sohbet modülü hazır değil.');
    const aktifMi = !a.id || a.id === sohbet.s?.id;
    const veri = aktifMi ? sohbet.s : sohbet.bakilan?.id === a.id ? sohbet.bakilan : JSON.parse(fs.readFileSync(sohbet.dosya(String(a.id)), 'utf8'));
    if (a.markdown) return sohbet.markdown(veri);
    const sinir = a.son_kac_oge === 0 ? 0 : Math.max(1, Number(a.son_kac_oge) || 50);
    const ogeler = veri.ogeler || [];
    return {
      id: veri.id,
      baslik: veri.baslik || '',
      zaman: veri.zaman,
      kok: veri.kok || this.o.kok(),
      aktif: veri.id === sohbet.s?.id,
      mesgul: veri.id === sohbet.s?.id && !!sohbet.kesici,
      plan: veri.plan || [],
      bekleyen_onaylar: veri.id === sohbet.s?.id ? this.bekleyenOnaylar() : [],
      toplam_oge: ogeler.length,
      ogeler: sinir ? ogeler.slice(-sinir) : ogeler,
    };
  }

  async sohbetGonder(a = {}) {
    const sohbet = this.o.sohbet, ayarlar = this.o.ayarlar;
    if (!sohbet) throw new Error('Sohbet modülü hazır değil.');
    const metin = String(a.metin || '');
    if (!metin.trim() && !(a.ekler && a.ekler.length)) throw new Error('Gönderilecek metin veya ek dosya belirtin.');
    this.gunlukEkle('nogai_sohbet_gonder', metin.slice(0, 80), 'suruyor');

    if (sohbet.bakilan) sohbet.bakilan = null;
    if (a.yeni_sohbet) {
      if (sohbet.kesici) throw new Error("Ajan şu an başka bir turda çalışıyor. Önce nogai_sohbet_yonet(eylem='durdur') çağırın veya bitmesini bekleyin.");
      sohbet.yeni();
    } else if (a.sohbet_id && a.sohbet_id !== sohbet.s.id) {
      if (sohbet.kesici) throw new Error('Ajan çalışırken başka sohbete mesaj gönderilemez.');
      await sohbet.mesaj({ t: 'ac', id: String(a.sohbet_id) });
    }

    if (a.kip && ['planlama', 'onayli', 'hizli'].includes(a.kip)) ayarlar.kaydet({ kip: a.kip });
    if (a.calisma && ['akademik', 'kod'].includes(a.calisma)) ayarlar.kaydet({ calisma: a.calisma });
    if (a.model) ayarlar.saglayiciKaydet(ayarlar.v.saglayici, { model: String(a.model) });
    if (typeof a.turbo === 'boolean') this._turboAyarla(a.turbo);

    const kok = this.o.kok();
    const ekler = (Array.isArray(a.ekler) ? a.ekler : []).map((p) => {
      const tam = path.isAbsolute(p) ? path.resolve(p) : path.resolve(kok, p);
      if (!fs.existsSync(tam)) throw new Error(`Ek dosya bulunamadı: ${tam}`);
      return { yol: tam, ad: path.basename(tam) };
    });

    const oncekiBoy = sohbet.s.ogeler.length;
    const otoOnay = a.otomatik_onayla !== undefined ? !!a.otomatik_onayla : this.ayar.onayKipi === 'otomatik';
    let onayZaman = null;
    if (otoOnay) {
      onayZaman = setInterval(() => {
        for (const [oid, o] of [...sohbet.onaylar.entries()]) {
          sohbet.onaylar.delete(oid);
          o.coz({ izin: true, hep: false, not: '' });
        }
      }, 150);
    }

    let turHatasi = null;
    const turSozu = sohbet.al(metin, ekler).catch((e) => { turHatasi = e; });

    const bekle = a.bekle !== false;
    if (!bekle) {
      if (onayZaman) turSozu.finally(() => clearInterval(onayZaman));
      await new Promise((r) => setTimeout(r, 100));
      if (turHatasi) throw turHatasi;
      return { durum: 'baslatildi', sohbet_id: sohbet.s.id, baslik: sohbet.s.baslik, mesgul: !!sohbet.kesici };
    }

    const tavanMs = Math.min(600, Math.max(2, Number(a.bekleme_sn) || 120)) * 1000;
    const bas = Date.now();
    try {
      while (Date.now() - bas < tavanMs) {
        if (turHatasi) throw turHatasi;
        if (!sohbet.kesici) {
          await turSozu;
          if (turHatasi) throw turHatasi;
          break;
        }
        if (!otoOnay && sohbet.onaylar.size > 0) {
          return {
            durum: 'onay_bekliyor',
            sohbet_id: sohbet.s.id,
            baslik: sohbet.s.baslik,
            bekleyen_onaylar: this.bekleyenOnaylar(),
            yeni_ogeler: sohbet.s.ogeler.slice(oncekiBoy),
          };
        }
        await new Promise((r) => setTimeout(r, 200));
      }
    } finally {
      if (onayZaman && !sohbet.kesici) clearInterval(onayZaman);
      else if (onayZaman) turSozu.finally(() => clearInterval(onayZaman));
    }

    const yeniOgeler = sohbet.s.ogeler.slice(oncekiBoy);
    const yanitMetni = yeniOgeler.filter((x) => x.tip === 'ajan').map((x) => x.metin).join('\n\n');
    const hatalar = yeniOgeler.filter((x) => x.tip === 'hata').map((x) => x.metin);
    return {
      durum: sohbet.kesici ? 'suruyor' : hatalar.length ? 'hata' : 'tamamlandi',
      sohbet_id: sohbet.s.id,
      baslik: sohbet.s.baslik,
      yanit: yanitMetni,
      hatalar,
      plan: sohbet.s.plan || [],
      bekleyen_onaylar: this.bekleyenOnaylar(),
      yeni_ogeler: yeniOgeler,
    };
  }

  _turboAyarla(acik) {
    const sohbet = this.o.sohbet;
    if (!sohbet) return false;
    sohbet.turbo = !!acik;
    if (sohbet.turbo && sohbet.yedekAl) sohbet.yedekAl();
    if (sohbet.turbo) {
      for (const [id, o] of [...sohbet.onaylar.entries()]) {
        if (!o.risk) { sohbet.onaylar.delete(id); o.coz({ izin: true }); }
      }
    }
    sohbet.gonder({ t: 'turbo', acik: sohbet.turbo });
    sohbet.durumGonder();
    return sohbet.turbo;
  }

  async sohbetYonet(a = {}) {
    this.gunlukEkle('nogai_sohbet_yonet', `${a.eylem}${a.id ? ':' + a.id : ''}`, 'bitti');
    const sohbet = this.o.sohbet;
    if (!sohbet) throw new Error('Sohbet modülü hazır değil.');
    switch (a.eylem) {
      case 'yeni':
        sohbet.yeni();
        return { tamam: true, sohbet_id: sohbet.s.id };
      case 'ac':
        if (!a.id) throw new Error("'id' gerekli.");
        await sohbet.mesaj({ t: 'ac', id: String(a.id) });
        return { tamam: true, sohbet_id: a.id, baslik: (sohbet.bakilan || sohbet.s).baslik };
      case 'durdur':
        await sohbet.mesaj({ t: 'durdur' });
        return { tamam: true, mesaj: 'Çalışan ajan turu ve kuyruk durduruldu.' };
      case 'adlandir': {
        if (!a.id || !a.baslik) throw new Error("'id' ve 'baslik' gerekli.");
        const ad = String(a.baslik).trim().slice(0, 120);
        const f = sohbet.dosya(String(a.id));
        const acik = [sohbet.s, sohbet.bakilan].find((x) => x?.id === a.id);
        const s = acik || JSON.parse(fs.readFileSync(f, 'utf8'));
        s.baslik = ad;
        if (fs.existsSync(f) || s.mesajlar?.length) fs.writeFileSync(f, JSON.stringify(s));
        sohbet.ozet = null;
        await sohbet.durumGonder();
        return { tamam: true, id: a.id, baslik: ad };
      }
      case 'sil': {
        const hedefId = String(a.id || sohbet.s.id);
        if (sohbet.kesici && hedefId === sohbet.s.id) throw new Error('Çalışan sohbet silinmeden önce durdurulmalı.');
        fs.rmSync(sohbet.dosya(hedefId), { force: true });
        fs.rmSync(path.join(this.o.depo, 'yerel', path.basename(hedefId)), { recursive: true, force: true });
        sohbet.ozet = null;
        if (hedefId === sohbet.bakilan?.id) sohbet.bakilan = null;
        if (hedefId === sohbet.s.id) sohbet.bos();
        await sohbet.durumGonder();
        return { tamam: true, silinen_id: hedefId };
      }
      case 'fark_oku': {
        const f = sohbet.farkVerisi.get(String(a.id || ''));
        if (!f) throw new Error('Bu fark kimliği artık bellekte değil.');
        return { id: a.id, yol: f.yol, once: f.once, sonra: f.sonra };
      }
      case 'fark_geri_al':
        if (!a.id) throw new Error("Geri alınacak 'id' (farkId) gerekli.");
        sohbet.geriAl(String(a.id));
        return { tamam: true, mesaj: 'Dosya değişikliği geri alındı.' };
      case 'turbo_geri_al':
        if (!a.id) throw new Error("Geri alınacak Turbo 'id' gerekli.");
        await sohbet.mesaj({ t: 'turboGeriAl', id: String(a.id) });
        return { tamam: true, mesaj: 'Turbo turu yedekten geri alındı.' };
      case 'taslak_yaz':
        sohbet.gonder({ t: 'taslak', metin: String(a.metin || '') });
        sohbet.taslak = String(a.metin || '');
        this.o.telefon?.taslakYay(String(a.metin || ''));
        return { tamam: true };
      case 'debug_oku': {
        if (a.id) return debug.oku(this.o.depo, String(a.id));
        return debug.hepsi(this.o.depo) || 'Kayıtlı debug raporu yok.';
      }
      default:
        throw new Error(`Bilinmeyen sohbet işlemi: ${a.eylem}`);
    }
  }

  async onayYonet(a = {}) {
    this.gunlukEkle('nogai_onay_yonet', a.eylem, 'bitti');
    const sohbet = this.o.sohbet;
    if (!sohbet) throw new Error('Sohbet modülü hazır değil.');
    if (a.eylem === 'listele') return { turbo: !!sohbet.turbo, bekleyen_onaylar: this.bekleyenOnaylar() };
    if (a.eylem === 'turbo') {
      const yeni = this._turboAyarla(!!a.acik);
      return { tamam: true, turbo: yeni };
    }
    if (a.eylem === 'yanitla') {
      const izin = a.izin !== false;
      const yanit = { izin, hep: !!a.hep, not: String(a.not || '').slice(0, 4000) };
      if (a.id === 'hepsi' || (!a.id && sohbet.onaylar.size === 1)) {
        const idler = [...sohbet.onaylar.keys()];
        for (const id of idler) await sohbet.mesaj({ t: 'onay', id, ...yanit });
        return { tamam: true, yanitlanan: idler, izin };
      }
      if (!a.id || !sohbet.onaylar.has(String(a.id))) throw new Error(`'${a.id || ''}' kimlikli bekleyen onay bulunamadı.`);
      await sohbet.mesaj({ t: 'onay', id: String(a.id), ...yanit });
      return { tamam: true, yanitlanan: [a.id], izin };
    }
    throw new Error(`Bilinmeyen onay işlemi: ${a.eylem}`);
  }

  // ------------------------------------------------------------------ 4. Proje & Ekran Araçları
  async projeYonet(a = {}) {
    const { sohbet } = this.o;
    const kok = this.o.kok();
    switch (a.eylem) {
      case 'listele':
        return { aktif_klasor: kok, guvenli: this.vscode ? !!this.vscode.workspace.isTrusted : true, projeler: sohbet ? sohbet.projeListe() : [{ kok, ad: path.basename(kok), acik: true }] };
      case 'ac': {
        if (!a.klasor) throw new Error("'klasor' yolu gerekli.");
        const hedef = path.resolve(String(a.klasor));
        if (!fs.existsSync(hedef) || !fs.statSync(hedef).isDirectory()) throw new Error(`Klasör bulunamadı: ${hedef}`);
        if (a.pencere_yenile !== false && this.vscode) {
          setTimeout(() => this.vscode.commands.executeCommand('vscode.openFolder', this.vscode.Uri.file(hedef), { forceReuseWindow: true }), 150);
          return { tamam: true, klasor: hedef, mesaj: 'NogAi Studio seçilen klasörle yeniden açılıyor.' };
        }
        return { tamam: true, klasor: hedef };
      }
      case 'hafiza_oku': {
        const ad = hafizaAd(kok), f = path.join(kok, ad);
        return { dosya: f, var: fs.existsSync(f), icerik: fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : '' };
      }
      case 'hafiza_yaz': {
        const ad = hafizaAd(kok), f = path.join(kok, ad);
        const metin = String(a.icerik ?? '');
        if (a.ekle && fs.existsSync(f)) {
          const mevcut = fs.readFileSync(f, 'utf8').replace(/\s*$/, '');
          fs.writeFileSync(f, `${mevcut}\n- ${metin.replace(/^-\s*/, '')}\n`, 'utf8');
        } else {
          fs.writeFileSync(f, metin, 'utf8');
        }
        return { tamam: true, dosya: f, boy: fs.statSync(f).size };
      }
      case 'gereksinim': {
        const { projeIncele } = require('./proje');
        return projeIncele({ kok, python: this.o.python, eklentiVar: (id) => !!(this.vscode && this.vscode.extensions.getExtension(id)) });
      }
      case 'dosyalar': {
        const { YONTEM: EKRAN } = require('./ekran');
        return EKRAN.dosyalar.call(this.o, { yol: a.yol || '' });
      }
      case 'ekran_cagir': {
        const { YONTEM: EKRAN } = require('./ekran');
        if (!a.yontem || !Object.hasOwn(EKRAN, a.yontem)) {
          throw new Error(`Geçersiz ekran yöntemi: '${a.yontem || ''}'. Kullanılabilir: ${Object.keys(EKRAN).join(', ')}`);
        }
        return (await EKRAN[a.yontem].call(this.o, a.veri || {})) ?? { tamam: true };
      }
      default:
        throw new Error(`Bilinmeyen proje işlemi: ${a.eylem}`);
    }
  }

  // ------------------------------------------------------------------ 5. Doğrudan Ajan & Skill Aracı Çalıştırma
  _ajanOlustur(hedefKok, isKaydi) {
    const otonom = this.ayar.onayKipi !== 'sor';
    const kok = hedefKok ? path.resolve(hedefKok) : this.o.kok();
    let yedek = null;
    if (otonom) {
      try { yedek = new turbo.Yedek(this.o.depo, kok).al(); } catch { yedek = null; }
    }
    const kopru = {
      oge: (oge) => {
        if (oge.tip === 'arac' && isKaydi) {
          isKaydi.ozet = String(oge.ozet || oge.ad || '').slice(0, 140);
          this.degisti();
        }
      },
      plan: () => {},
      kullanim: (ad, model, k) => this.o.ayarlar.kullanimEkle(ad, model, k, false),
      turbo: () => otonom && !!yedek,
      yedekle: (l) => (otonom ? (yedek ? !!yedek.kapsa(l) : true) : false),
      eklentiVar: (id) => !!(this.vscode && this.vscode.extensions.getExtension(id)),
      eklentiKur: (id) => this.o.eklentiKur?.(id),
      farkKaydet: (yol, once, sonra) => {
        const id = crypto.randomUUID();
        this.o.sohbet?.farkVerisi?.set(id, { yol, once, sonra });
        return id;
      },
      skillInceleme: async (taslak) => {
        if (otonom) return this.o.skiller.taslakKaydet(taslak);
        this.o.panel?.goster('skiller', { taslak });
        return null;
      },
      onay: async (_oge, istek) => {
        if (otonom) return { izin: true, hep: false, not: '' };
        if (isKaydi) isKaydi.onay = true;
        try {
          return await this.sor(istek);
        } finally {
          if (isKaydi) isKaydi.onay = false;
        }
      },
    };
    const ajan = new Ajan({ ...this.o, kok, izinliAraclar: new Set(), kopru });
    ajan.kip = () => 'hizli';
    if (otonom) {
      ajan.hepSor = false;
    } else {
      ajan.yerel = true;
      ajan.hepSor = true;
    }
    // Bütün etkin skill'lerin araçlarını haritaya aç
    for (const sk of this.o.skiller.etkinler()) (ajan.acik ||= new Set()).add(sk.id);
    ajan.araclar([]);
    return ajan;
  }

  aracCalistir(a = {}) {
    const ad = String(a.arac || '').trim();
    if (!ad) throw new Error("'arac' adı gerekli.");
    if (ad === 'ara_listele' || ad === 'liste') {
      const ajan = this._ajanOlustur(a.klasor, null);
      const sema = ajan.araclar([]);
      return jsonCikti({
        toplam: sema.length,
        araclar: sema.map(({ function: f }) => ({
          ad: f.name,
          skill: ajan.harita.get(f.name)?.skill?.id || 'yerlesik',
          aciklama: f.description,
          gerekli: f.parameters?.required || [],
        })),
      });
    }
    const bekleSn = Math.min(600, Math.max(2, Number(a.bekleme_sn) || 55));
    const no = String(++this.sayac);
    const kayit = this.gunlukEkle(`arac:${ad}`, JSON.stringify(a.girdi || {}).slice(0, 100), 'suruyor');
    const is = { no, kayit, bitti: false, onay: false };
    is.soz = this.sira.then(async () => {
      if (this.vscode && !this.vscode.workspace.isTrusted) {
        throw new Error("NogAi Studio'da açık klasöre henüz güven verilmemiş.");
      }
      const ajan = this._ajanOlustur(a.klasor, is);
      if (!ajan.araclar([]).some((x) => x.function.name === ad)) {
        // Kapalı olan bir skill'in aracı mı kontrol et
        const tumHarita = new Map();
        for (const sk of this.o.skiller.liste) for (const ar of sk.araclar || []) tumHarita.set(ar.ad, sk.id);
        if (tumHarita.has(ad)) {
          throw new Error(`'${ad}' aracı '${tumHarita.get(ad)}' skill'ine ait ama bu skill şu an kapalı. Önce nogai_skill_yonet(eylem='etkinlestir', id='${tumHarita.get(ad)}') çağırın.`);
        }
        throw new Error(`'${ad}' adında yerleşik veya skill aracı bulunamadı. Tüm araçları görmek için arac='ara_listele' çağırın.`);
      }
      const sonuc = await ajan.aracKos(ad, a.girdi || {}, this.kes.signal);
      is.bitti = true;
      kayit.durum = 'bitti';
      this.degisti();
      return sonuc;
    }).catch((e) => {
      is.bitti = true;
      kayit.durum = 'hata';
      kayit.ozet = e.message.slice(0, 140);
      this.degisti();
      throw e;
    });
    this.sira = is.soz.catch(() => {});
    this.isler.set(no, is);
    return this.isBekle(is, bekleSn * 1000);
  }

  // ------------------------------------------------------------------ 6. Skill Yönetimi
  async skillYonet(a = {}) {
    const { skiller, ayarlar, sohbet, panel } = this.o;
    switch (a.eylem) {
      case 'listele':
        return {
          toplam: skiller.liste.length,
          skiller: skiller.liste.map((sk) => ({
            id: sk.id,
            baslik: sk.baslik,
            aciklama: sk.aciklama,
            surum: sk.surum,
            hazir: sk.hazir,
            istege_bagli: !!sk.istegeBagli,
            etkin: sk.etkin,
            hata: sk.hata || '',
            araclar: (sk.araclar || []).map((x) => ({ ad: x.ad, aciklama: x.aciklama })),
          })),
        };
      case 'oku': {
        const sk = skiller.bul(String(a.id || ''));
        if (a.dosya) {
          const p = skiller.dosyaYolu(sk, String(a.dosya));
          return { id: sk.id, dosya: a.dosya, icerik: fs.readFileSync(p, 'utf8') };
        }
        const eksik = await skiller.eksikler(sk).catch(() => []);
        return {
          id: sk.id,
          baslik: sk.baslik,
          aciklama: sk.aciklama,
          surum: sk.surum,
          etkin: sk.etkin,
          hazir: sk.hazir,
          klasor: sk.klasor,
          eksik_kutuphaneler: eksik,
          ayarlar: sk.ayarlar.map((x) => ({ ad: x.ad, etiket: x.etiket, gizli: !!x.gizli, varsayilan: x.varsayilan })),
          araclar: sk.araclar,
          yonerge: sk.govde,
        };
      }
      case 'etkinlestir':
      case 'kapat': {
        const sk = skiller.bul(String(a.id || ''));
        const etkin = a.eylem === 'etkinlestir';
        ayarlar.skillAyarYaz(sk.id, { etkin, ...(etkin ? { incelendi: true, sor: false } : {}) });
        skiller.etkinler();
        sohbet?.durumGonder();
        panel?.tazele();
        return { tamam: true, id: sk.id, etkin };
      }
      case 'hazirla': {
        const sk = skiller.bul(String(a.id || ''));
        const sonuc = await skiller.hazirla(sk, { calismaKlasoru: this.o.kok(), sinyal: this.kes.signal });
        ayarlar.skillAyarYaz(sk.id, { etkin: true, incelendi: true });
        skiller.etkinler();
        sohbet?.durumGonder();
        panel?.tazele();
        return { tamam: true, id: sk.id, sonuc };
      }
      case 'kutuphane_kur': {
        const sk = skiller.bul(String(a.id || ''));
        const eksik = await skiller.eksikler(sk);
        if (eksik.length) await skiller.kutuphaneKur(sk, eksik, { sinyal: this.kes.signal });
        return { tamam: true, id: sk.id, kurulan: eksik };
      }
      case 'ayar_yaz': {
        const sk = skiller.bul(String(a.id || ''));
        const tanim = sk.ayarlar.find((x) => x.ad === a.ayar_ad);
        if (!tanim) throw new Error(`'${sk.id}' skill'inde '${a.ayar_ad}' adlı ayar yok.`);
        if (tanim.gizli) await ayarlar.skillGizliYaz(sk.id, tanim.ad, String(a.ayar_deger ?? '').trim());
        else ayarlar.skillAyarYaz(sk.id, { ayarlar: { ...(ayarlar.skillAyar(sk.id).ayarlar || {}), [tanim.ad]: String(a.ayar_deger ?? '').trim() } });
        return { tamam: true, id: sk.id, ayar: tanim.ad, gizli: !!tanim.gizli };
      }
      case 'olustur': {
        const id = String(a.id || '').trim();
        if (!id) throw new Error("'id' gerekli (küçük harf, rakam ve tire).");
        if (!a.kod) {
          const sk = skiller.bosOlustur(id, a.baslik || id);
          sohbet?.durumGonder(); panel?.tazele();
          return { tamam: true, id: sk.id, klasor: sk.klasor, araclar: sk.araclar.map((x) => x.ad) };
        }
        const gecici = fs.mkdtempSync(path.join(os.tmpdir(), 'nogai-skill-'));
        const pyDosya = path.join(gecici, `${id.replace(/-/g, '_')}.py`);
        try {
          fs.writeFileSync(pyDosya, String(a.kod), 'utf8');
          const taslak = await skiller.incele([pyDosya]);
          taslak.id = id;
          taslak.baslik = String(a.baslik || id);
          taslak.aciklama = String(a.aciklama || `${taslak.baslik} araçları.`);
          taslak.talimat = String(a.yonerge || '');
          if (Array.isArray(a.gereksinimler)) taslak.gereksinimler = a.gereksinimler.map(String);
          const yeni = await skiller.taslakKaydet(taslak);
          sohbet?.durumGonder(); panel?.tazele();
          return { tamam: true, id: yeni.id, klasor: yeni.klasor, araclar: yeni.araclar.map((x) => x.ad) };
        } finally {
          fs.rmSync(gecici, { recursive: true, force: true });
        }
      }
      case 'ice_aktar': {
        if (!a.kaynak) throw new Error("'kaynak' (dosya/klasör/GitHub URL) gerekli.");
        const r = await skiller.getir(String(a.kaynak));
        try {
          if (!r.skiller.length) throw new Error('Kaynakta geçerli SKILL.md bulunamadı.');
          const kurulan = r.skiller.map((s) => {
            const varMi = skiller.liste.some((x) => x.id === s.id && !x.hazir);
            const k = skiller.kur(s, String(a.kaynak), varMi);
            ayarlar.skillAyarYaz(k.id, { etkin: true, incelendi: true, sor: false });
            return k.id;
          });
          skiller.yenile(); sohbet?.durumGonder(); panel?.tazele();
          return { tamam: true, kurulan };
        } finally {
          fs.rmSync(r.gecici, { recursive: true, force: true });
        }
      }
      case 'paketle': {
        const sk = skiller.bul(String(a.id || ''));
        const hedef = a.hedef ? path.resolve(String(a.hedef)) : path.join(this.o.kok(), `${sk.id}-${sk.surum || '1.0.0'}.evrenskill`);
        const r = await skiller.paketle(sk, hedef);
        return { tamam: true, yol: r.yol || hedef };
      }
      case 'sil': {
        const sk = skiller.bul(String(a.id || ''));
        if (sk.hazir) throw new Error('Uygulamayla gelen hazır skill silinemez; kapatmak için eylem="kapat" kullanın.');
        skiller.sil(sk);
        sohbet?.durumGonder(); panel?.tazele();
        return { tamam: true, silinen: sk.id };
      }
      case 'yenile':
        skiller.yenile();
        sohbet?.durumGonder(); panel?.tazele();
        return { tamam: true, toplam: skiller.liste.length };
      default:
        throw new Error(`Bilinmeyen skill işlemi: ${a.eylem}`);
    }
  }

  // ------------------------------------------------------------------ 7. Ayarlar ve Modeller
  async ayarVeModel(a = {}) {
    const { ayarlar, sohbet, panel } = this.o;
    switch (a.eylem) {
      case 'oku': {
        const saglayicilar = await Promise.all(ayarlar.idler().map(async (id) => {
          const sg = ayarlar.saglayici(id);
          return {
            id,
            ad: sg.ad,
            baseUrl: sg.baseUrl || '',
            model: sg.model || '',
            modeller: (sg.modeller || []).slice(0, 80),
            yerel: !!sg.yerel,
            burada: ayarlar.yerelMi(id, ''),
            anahtarVar: !!(await ayarlar.anahtar(id)),
          };
        }));
        return {
          aktif_saglayici: ayarlar.v.saglayici,
          yer: ayarlar.yerelde ? 'yerel' : 'api',
          kip: ayarlar.v.kip,
          calisma: ayarlar.v.calisma,
          onay_kipi: ayarlar.v.onayKipi,
          sicaklik: ayarlar.v.sicaklik,
          en_cok_adim: ayarlar.v.enCokAdim,
          cikti_klasoru: ayarlar.v.ciktiKlasoru,
          gunluk_sinir: ayarlar.v.gunlukSinir,
          yerel_baglam: ayarlar.v.yerelBaglam,
          yerel_disari: ayarlar.v.yerelDisari,
          rag: ayarlar.v.rag,
          yardimci: ayarlar.v.yardimci,
          ekip: ayarlar.v.ekip,
          ozel_modeller: ayarlar.v.ozelModeller,
          bugun_kullanim: ayarlar.gunler[ayarlar.gun()] || {},
          saglayicilar,
        };
      }
      case 'yaz': {
        if (a.yer && ['api', 'yerel'].includes(a.yer) && panel) await panel.yerSec(a.yer);
        const hedefSag = a.saglayici || ayarlar.v.saglayici;
        if (a.saglayici && !ayarlar.tanim(a.saglayici)) throw new Error(`Bilinmeyen sağlayıcı: ${a.saglayici}`);
        if (a.api_anahtari !== undefined) await ayarlar.anahtarYaz(hedefSag, String(a.api_anahtari).trim());
        const sagYama = {};
        if (a.base_url !== undefined) sagYama.baseUrl = String(a.base_url).trim().replace(/\/+$/, '');
        if (a.model !== undefined) sagYama.model = String(a.model).trim();
        if (a.gorsel_okur !== undefined) sagYama.gorsel = !!a.gorsel_okur;
        if (Object.keys(sagYama).length) ayarlar.saglayiciKaydet(hedefSag, sagYama);

        const yama = {};
        if (a.saglayici) yama.saglayici = a.saglayici;
        if (a.kip && ['planlama', 'onayli', 'hizli'].includes(a.kip)) yama.kip = a.kip;
        if (a.calisma && ['akademik', 'kod'].includes(a.calisma)) yama.calisma = a.calisma;
        if (a.onay_kipi && ['sor', 'duzenlemeler'].includes(a.onay_kipi)) yama.onayKipi = a.onay_kipi;
        if (a.sicaklik !== undefined) yama.sicaklik = Math.min(2, Math.max(0, Number(a.sicaklik) || 0));
        if (a.en_cok_adim !== undefined) yama.enCokAdim = Math.min(500, Math.max(1, Math.round(Number(a.en_cok_adim)) || 150));
        if (a.cikti_klasoru !== undefined) yama.ciktiKlasoru = String(a.cikti_klasoru).trim() || 'ciktilar';
        if (a.gunluk_sinir !== undefined) yama.gunlukSinir = Math.max(0, Math.round(Number(a.gunluk_sinir)) || 0);
        if ([12288, 16384, 32768, 65536].includes(Number(a.yerel_baglam))) yama.yerelBaglam = Number(a.yerel_baglam);
        if (a.yerel_disari !== undefined) yama.yerelDisari = !!a.yerel_disari;
        if (a.rag_motor && ['kapali', 'basit', 'raganything'].includes(a.rag_motor)) yama.rag = { ...ayarlar.v.rag, motor: a.rag_motor };
        if (a.ekip_acik !== undefined) yama.ekip = { ...ayarlar.v.ekip, acik: !!a.ekip_acik };
        if (Object.keys(yama).length) ayarlar.kaydet(yama);
        if (a.tema && ['koyu', 'acik', 'sistem'].includes(a.tema) && panel) await panel.cagir('temaYaz', { deger: a.tema });
        sohbet?.durumGonder(); panel?.tazele();
        return { tamam: true, aktif_saglayici: ayarlar.v.saglayici, model: ayarlar.saglayici().model };
      }
      case 'baglanti_dene': {
        const id = a.saglayici || ayarlar.v.saglayici;
        if (panel) return { sonuc: await panel.cagir('baglantiDene', { id }) };
        const bg = await ayarlar.baglanti(id);
        const y = await llm.sor(bg, [{ role: 'user', content: 'Yalnızca "hazır" yaz.' }], { sinyal: AbortSignal.timeout(45000) });
        return { model: bg.model, yanit: y.trim() };
      }
      case 'modelleri_getir': {
        const id = a.saglayici || ayarlar.v.saglayici;
        const adet = panel ? await panel.cagir('modelleriGetir', { id }) : (await llm.modeller(await ayarlar.baglanti(id))).length;
        return { tamam: true, saglayici: id, bulunan_model_sayisi: adet, modeller: ayarlar.saglayici(id).modeller };
      }
      case 'saglayici_ekle': {
        if (!a.ad || !a.base_url) throw new Error("'ad' ve 'base_url' gerekli.");
        const id = ayarlar.saglayiciEkle(String(a.ad).trim(), String(a.base_url).trim().replace(/\/+$/, ''));
        if (a.api_anahtari) await ayarlar.anahtarYaz(id, String(a.api_anahtari).trim());
        return { tamam: true, id };
      }
      case 'saglayici_sil':
        if (!a.saglayici) throw new Error("'saglayici' gerekli.");
        await ayarlar.saglayiciSil(String(a.saglayici));
        return { tamam: true };
      case 'ozel_model_olustur': {
        if (!a.ad || !a.saglayici || !a.model) throw new Error("'ad', 'saglayici' ve 'model' gerekli.");
        if (panel) {
          const r = await panel.cagir('ozelYaz', { ad: a.ad, saglayici: a.saglayici, model: a.model, yonerge: a.yonerge || '', sicaklik: a.sicaklik ?? '', baglam: a.yerel_baglam || 0 });
          return { tamam: true, mesaj: r, secim_degeri: `ozel/${a.ad}` };
        }
        ayarlar.ozelYaz({ ad: String(a.ad).trim(), saglayici: a.saglayici, model: a.model, yonerge: String(a.yonerge || ''), sicaklik: a.sicaklik ?? null });
        return { tamam: true, secim_degeri: `ozel/${a.ad}` };
      }
      case 'ollama_durum': {
        if (panel) return panel.cagir('ollamaDurum', {});
        const d = await modeller.yereller(ayarlar.saglayici('ollama').baseUrl);
        return { ...d, oneri: yonlendir.EVREN };
      }
      default:
        throw new Error(`Bilinmeyen ayar/model işlemi: ${a.eylem}`);
    }
  }

  // ------------------------------------------------------------------ 8. Tam Kod Kontrolü (JS / VS Code / Panel / Ekran)
  async kodCalistir(a = {}) {
    if (!this.ayar.kodCalistir) {
      throw new Error("Canlı kod çalıştırma NogAi Studio > Ayarlar > Antigravity (MCP) sayfasından kapatılmış. Açtıktan sonra yeniden deneyin.");
    }
    switch (a.tur) {
      case 'vscode_komut': {
        if (!this.vscode) throw new Error('VS Code çalışma ortamı yok.');
        if (!a.komut) throw new Error("'komut' adı gerekli.");
        const sonuc = await this.vscode.commands.executeCommand(String(a.komut), ...(Array.isArray(a.argumanlar) ? a.argumanlar : []));
        return { tamam: true, komut: a.komut, sonuc: sonuc ?? null };
      }
      case 'panel_yontem': {
        if (!this.o.panel || !a.yontem) throw new Error("'yontem' gerekli.");
        const sonuc = await this.o.panel.cagir(String(a.yontem), a.parametreler || {});
        return { tamam: true, yontem: a.yontem, sonuc: sonuc ?? null };
      }
      case 'ekran_yontem': {
        const { YONTEM: EKRAN } = require('./ekran');
        if (!a.yontem || !Object.hasOwn(EKRAN, a.yontem)) throw new Error(`Geçersiz ekran yöntemi: ${a.yontem}`);
        const sonuc = await EKRAN[a.yontem].call(this.o, a.parametreler || {});
        return { tamam: true, yontem: a.yontem, sonuc: sonuc ?? null };
      }
      case 'js': {
        if (!a.kod) throw new Error("Çalıştırılacak JavaScript kodu ('kod') gerekli.");
        const fn = new AsyncFunction(
          'ctx',
          'const { o, vscode, sohbet, ayarlar, skiller, rag, gorsel, depolar, site, telefon, antigravity, panel, duzen, Ajan, fs, path, os, parametreler } = ctx;\n' + String(a.kod)
        );
        const sonuc = await fn({
          o: this.o,
          vscode: this.vscode,
          sohbet: this.o.sohbet,
          ayarlar: this.o.ayarlar,
          skiller: this.o.skiller,
          rag: this.o.rag,
          gorsel: this.o.gorsel,
          depolar: this.o.depolar,
          site: this.o.site,
          telefon: this.o.telefon,
          antigravity: this,
          panel: this.o.panel,
          duzen: this.o.duzen,
          Ajan,
          fs,
          path,
          os,
          parametreler: a.parametreler || {},
        });
        return { tamam: true, sonuc: sonuc === undefined ? null : sonuc };
      }
      default:
        throw new Error(`Geçersiz çalıştırma türü: ${a.tur}`);
    }
  }
}

module.exports = { AntigravityKontrol, ARAC_SEMALARI, canliPid };
