'use strict';
// Kullanıcı ayarları (JSON) ve API anahtarları (işletim sistemi kasası).
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const yonlendir = require('./yonlendir');
const yerel = require('./yerel');
const modeller = require('./modeller');

const SAGLAYICILAR = {
  evren: {
    ad: 'Evren', baseUrl: 'https://evren-llmapi.ssyz.org.tr/v1', sartlar: true,
    modeller: ['deepseek-v4.1-flash', 'deepseek-v4-flash', 'glm-5.3', 'qwen3.8-flash-next', 'gemma-4-31b'],
  },
  // Bilgisayarda kurulu resmi programlar: kullanıcının kendi hesabı, API anahtarı gerekmez.
  'codex-yerel': { ad: 'ChatGPT Codex (bu bilgisayar)', baseUrl: '', yerel: true, anahtarsiz: true },
  'agy-yerel': { ad: 'Gemini, Antigravity CLI (bu bilgisayar)', baseUrl: '', yerel: true, anahtarsiz: true },
  'copilot-yerel': { ad: 'GitHub Copilot CLI (bu bilgisayar)', baseUrl: '', yerel: true, anahtarsiz: true },
  openai: { ad: 'OpenAI', baseUrl: 'https://api.openai.com/v1' },
  gemini: { ad: 'Google Gemini', baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai' },
  anthropic: { ad: 'Anthropic Claude', baseUrl: 'https://api.anthropic.com/v1' },
  deepseek: { ad: 'DeepSeek', baseUrl: 'https://api.deepseek.com' },
  groq: { ad: 'Groq', baseUrl: 'https://api.groq.com/openai/v1' },
  mistral: { ad: 'Mistral', baseUrl: 'https://api.mistral.ai/v1' },
  xai: { ad: 'xAI Grok', baseUrl: 'https://api.x.ai/v1' },
  together: { ad: 'Together AI', baseUrl: 'https://api.together.ai/v1' },
  cerebras: { ad: 'Cerebras', baseUrl: 'https://api.cerebras.ai/v1' },
  huggingface: { ad: 'Hugging Face', baseUrl: 'https://router.huggingface.co/v1' },
  openrouter: { ad: 'OpenRouter', baseUrl: 'https://openrouter.ai/api/v1' },
  // Geçit programı bu bilgisayarda çalışır ama istekler internetteki sağlayıcılara gider: yerel model sayılmaz. Anahtarı OmniRoute panelinde istenirse girilir.
  omniroute: { ad: 'OmniRoute (geçit)', baseUrl: 'http://localhost:20128/v1', anahtarIstege: true },
  ollama: { ad: 'Ollama (bu bilgisayar)', baseUrl: 'http://localhost:11434/v1', anahtarsiz: true },
  ozel: { ad: 'Başka bir adres', baseUrl: '' },
  // 1.17.0'da kaldırıldı. Seçili kalan eski ayar kendiliğinden ücretli API'ye geçmesin, kullanıcı yeni seçimini yapsın diye tanınır.
  'claude-yerel': { ad: 'Claude Code', baseUrl: '', yerel: true, kaldirildi: true, anahtarsiz: true },
};

const KALDIRILDI = "Claude Code bağlantısı kaldırıldı. Claude'u API anahtarıyla kullanın veya Ayarlar > Claude Desktop sayfasından NogAi skill'lerini Claude Desktop'a ekleyin.";

const VARSAYILAN = {
  saglayici: 'evren', saglayicilar: {}, ekSaglayicilar: {},   // ekSaglayicilar: kullanıcının eklediği OpenAI uyumlu adresler
  debug: true,              // her çalışmanın raporu (debug.md) bu bilgisayarda saklanır
  sicaklik: 0.2, enCokAdim: 150, kip: 'planlama',
  onayKipi: 'sor', ciktiKlasoru: 'ciktilar', python: '',
  rag: { motor: 'basit', gommeSaglayici: '', gommeModel: '', gommeBoyut: 0, ayristirici: 'mineru' },
  skill: {},
  yardimci: { acik: true, saglayici: 'evren', modeller: {} },   // OCR, ses, özet gibi ek işlerin gittiği yer
  ekModeller: {},           // sağlayıcı -> [{id, task, modalities}]: kullanıcının eklediği modeller
  ozelModeller: [],         // [{ad, saglayici, model, yonerge, sicaklik}]: kullanıcının kendi ayarıyla kullandığı modeller
  ekip: { acik: true, ayni: 3, modeller: {} },   // iş bölümü: aynı anda çalışan yardımcı model sayısı, işe göre elle seçilen model
  gorsel: { yer: '', modeller: '', ceviri: true, bicimler: [] },   // görsel modeli: 'api' | 'yerel' (boş: kurulu yerel model varsa yerel), model klasörü (boş: varsayılan), istemi İngilizceye çevirme
  gunlukSinir: 0,           // ana modelde günlük token sınırı; 0: sınırsız
  depo: { hesaplar: [], klasorler: [] },   // Git hesapları (anahtarları kasada) ve klasör-depo eşleşmeleri
  masaustu: { acik: false },   // skill'leri Claude Desktop'a açan yerel bağlantı
  antigravity: { acik: true, onayKipi: 'otomatik', kodCalistir: true }, // Antigravity tam kontrol MCP köprüsü
  site: '',   // güncelleme ve paket kaynağı: GitHub deposu (kullanici/depo) veya https sitesi
  yerelBaglam: 16384,       // bilgisayarda çalışan modele ayrılan bağlam (token)
  yerelDisari: false,       // yerel model seçiliyken ek işler internetteki API'ye gidebilir mi
  sonApi: '', sonYerel: '', // API / bu bilgisayar geçişinde dönülecek sağlayıcı
  calisma: 'akademik',      // akademik | kod: ajan ekranındaki sayfalar ve ajanın yönergesi
};

class Ayarlar {
  constructor(klasor, kasa) {
    this.dosya = path.join(klasor, 'ayarlar.json');
    this.kasa = kasa;
    fs.mkdirSync(klasor, { recursive: true });
    let veri = {};
    this.ilk = !fs.existsSync(this.dosya);
    try { veri = JSON.parse(fs.readFileSync(this.dosya, 'utf8')); } catch { /* ilk açılış */ }
    this.v = { ...structuredClone(VARSAYILAN), ...veri, rag: { ...VARSAYILAN.rag, ...(veri.rag || {}) }, yardimci: { ...structuredClone(VARSAYILAN.yardimci), ...(veri.yardimci || {}) }, ekip: { ...structuredClone(VARSAYILAN.ekip), ...(veri.ekip || {}) } };
    if (veri.enCokAdim === 30) this.v.enCokAdim = VARSAYILAN.enCokAdim;   // 1.4 ve öncesinin varsayılanı uzun işleri yarıda kesiyordu
    if (this.v.sonApi === 'claude-yerel') this.v.sonApi = '';
    this.kullanimDosyasi = path.join(klasor, 'kullanim.json');
    try { this.gunler = JSON.parse(fs.readFileSync(this.kullanimDosyasi, 'utf8')); } catch { this.gunler = {}; }
    this.dinleyiciler = new Set();
  }

  degisince(fn) { this.dinleyiciler.add(fn); return { dispose: () => this.dinleyiciler.delete(fn) }; }

  kaydet(yama = {}) {
    Object.assign(this.v, yama);
    const gecici = this.dosya + '.tmp';
    fs.writeFileSync(gecici, JSON.stringify(this.v, null, 2));
    fs.renameSync(gecici, this.dosya);
    for (const f of this.dinleyiciler) f();
  }

  tanim(id) { return Object.hasOwn(SAGLAYICILAR, id) ? SAGLAYICILAR[id] : /^ozel-[0-9a-f]{8}$/.test(id) && Object.hasOwn(this.v.ekSaglayicilar, id) ? { ...this.v.ekSaglayicilar[id], ek: true } : null; }
  idler() { const { ozel, ...l } = SAGLAYICILAR; return [...Object.keys(l).filter((id) => !l[id].kaldirildi || id === this.v.saglayici), ...Object.keys(this.v.ekSaglayicilar).filter((id) => this.tanim(id)), 'ozel']; }
  saglayiciEkle(ad, baseUrl) {
    const id = 'ozel-' + crypto.randomBytes(4).toString('hex');
    this.kaydet({ ekSaglayicilar: { ...this.v.ekSaglayicilar, [id]: { ad, baseUrl } }, saglayici: id });
    return id;
  }
  async saglayiciSil(id) {
    if (!this.tanim(id)?.ek) throw new Error('Yalnızca sizin eklediğiniz adresler silinebilir.');
    await this.anahtarYaz(id, '');
    for (const m of this.v.ozelModeller.filter((x) => x.saglayici === id)) this.ozelSil(m.ad);
    this.modelCikar(id, '');
    const { [id]: _, ...ekSaglayicilar } = this.v.ekSaglayicilar, { [id]: __, ...saglayicilar } = this.v.saglayicilar, y = this.v.yardimci, r = this.v.rag;
    this.kaydet({ ekSaglayicilar, saglayicilar, ...(this.v.saglayici === id ? { saglayici: 'evren' } : {}), ...(y.saglayici === id ? { yardimci: { ...y, saglayici: 'evren', modeller: {} } } : {}), ...(r.gommeSaglayici === id ? { rag: { ...r, gommeSaglayici: '', gommeBoyut: 0 } } : {}) });
  }

  // ---------------------------------------------------------------- bu bilgisayarda çalışan modeller
  /** Model bu bilgisayarda mı çalışıyor? Codex gibi programlar burada kurulu olsa da modelleri internettedir. */
  yerelMi(id, model) {
    const s = this.tanim(id) && this.saglayici(id);
    if (!s || !(id === 'ollama' || id === 'ozel' || s.ek)) return false;
    let ev; try { ev = new URL(s.baseUrl).hostname; } catch { return false; }
    if (!/^(localhost|127(\.\d+){3}|\[::1\])$/.test(ev)) return false;
    model ??= s.model;
    if (String(model).startsWith('ozel/')) model = this.v.ozelModeller.find((x) => x.saglayici === id && 'ozel/' + x.ad === model)?.model;
    return !modeller.bulutMu(model);
  }
  /** Ana model bu bilgisayarda çalışıyor. */
  get yerelde() { return this.yerelMi(this.v.saglayici); }
  /** Yerel kipte, kullanıcı ayrıca izin vermedikçe hiçbir ek iş internetteki modele gitmez. */
  gidebilir(id, model) { return !this.yerelde || !!this.v.yerelDisari || this.yerelMi(id, model); }
  /** Otomatik seçimde kullanılacak modeller: yereldeyken bulut modelleri çıkar, ajan için hazırlanmış olanlar öne geçer. */
  secilebilir(id) {
    const l = this.katalog(id);
    if (id !== 'ollama') return l;
    const y = l.filter((m) => !modeller.bulutMu(m.id)), h = y.filter((m) => modeller.HAZIR.test(m.id));
    return h.some((m) => yonlendir.tanimla(m).tur === 'sohbet') ? [...h, ...y.filter((m) => yonlendir.tanimla(m).tur !== 'sohbet')] : y;
  }
  /** Yerel modelin bağlam uzunluğu; internetteki modellerde undefined. */
  baglamBoyu(id, model) { return this.yerelMi(id, model) ? this.katalog(id).find((x) => x.id === model)?.baglam || (id === 'ollama' ? 4096 : this.v.yerelBaglam) : undefined; }

  saglayici(id = this.v.saglayici) {
    const taban = this.tanim(id) || SAGLAYICILAR.ozel;
    const s = { id, gorsel: false, ...taban, ...(taban.kaldirildi ? {} : this.v.saglayicilar[id] || {}) };
    const ek = (this.v.ekModeller[id] || []).filter((m) => yonlendir.tanimla(m).tur === 'sohbet').map((m) => m.id);
    s.modeller = [...new Set([...ek, ...(s.modeller?.length ? s.modeller : taban.modeller || [])])];
    s.model = s.model || (s.yerel ? '' : s.modeller[0] || '');
    return s;
  }

  saglayiciKaydet(id, yama) {
    this.v.saglayicilar[id] = { ...(this.v.saglayicilar[id] || {}), ...yama };
    this.kaydet();
  }

  async anahtar(id = this.v.saglayici) { return (await this.kasa.get('evren.anahtar.' + id)) || ''; }
  async anahtarYaz(id, deger) {
    if (deger) await this.kasa.store('evren.anahtar.' + id, deger);
    else await this.kasa.delete('evren.anahtar.' + id);
    for (const f of this.dinleyiciler) f();
  }

  // ---------------------------------------------------------------- eklenen ve özel modeller
  /** Özel modeller listelerde "ozel/<ad>" olarak görünür; istekte asıl model, yönerge ve sıcaklık kullanılır. */
  ozeller(id) { return this.v.ozelModeller.filter((m) => m.saglayici === id).map((m) => 'ozel/' + m.ad); }
  coz(id, model) {
    if (!String(model).startsWith('ozel/')) return { model };
    const m = this.v.ozelModeller.find((x) => x.saglayici === id && 'ozel/' + x.ad === model);
    if (!m) throw new Error(`"${String(model).slice(5)}" adlı özel model artık yok. Başka bir model seçin.`);
    return { model: m.model, yonerge: m.yonerge || '', ...(m.sicaklik === null || m.sicaklik === undefined ? {} : { sicaklik: m.sicaklik }) };
  }
  gorselMi(id, model) { const m = this.katalog(id).find((x) => x.id === model); return yonlendir.tanimla(m || { id: model }).gorsel; }
  modelEkle(id, m) { this.kaydet({ ekModeller: { ...this.v.ekModeller, [id]: [m, ...(this.v.ekModeller[id] || []).filter((x) => x.id !== m.id)] } }); }
  modelCikar(id, model) {
    this.kaydet({ ekModeller: { ...this.v.ekModeller, [id]: (this.v.ekModeller[id] || []).filter((x) => x.id !== model) }, ozelModeller: this.v.ozelModeller.filter((x) => !(x.saglayici === id && x.model === model)) });
    this.secimleriOnar(id);
  }
  ozelYaz(m) { this.kaydet({ ozelModeller: [m, ...this.v.ozelModeller.filter((x) => x.ad !== m.ad)] }); }
  ozelSil(ad) { const m = this.v.ozelModeller.find((x) => x.ad === ad); if (!m) return; this.kaydet({ ozelModeller: this.v.ozelModeller.filter((x) => x !== m) }); this.secimleriOnar(m.saglayici); }
  /** Silinen modele bakan seçimler otomatik seçime döner. */
  secimleriOnar(id) {
    const s = this.v.saglayicilar[id], var_ = (x) => this.saglayici(id).modeller.includes(x) || this.ozeller(id).includes(x);
    if (s?.model && s.model !== 'otomatik' && !var_(s.model)) this.v.saglayicilar[id] = { ...s, model: this.saglayici(id).modeller.length ? 'otomatik' : '' };
    const temiz = (l) => Object.fromEntries(Object.entries(l).filter(([, x]) => { const [sid, m] = String(x).split('::'); return !m || sid !== id || this.katalog(id).some((k) => k.id === m) || this.ozeller(id).includes(m); }));
    this.kaydet({ yardimci: { ...this.v.yardimci, modeller: temiz(this.v.yardimci.modeller) }, ekip: { ...this.v.ekip, modeller: temiz(this.v.ekip.modeller) } });
  }
  async kullanilir(id) { const s = this.tanim(id) && this.saglayici(id); return !!(s && !s.yerel && s.baseUrl && (s.anahtarsiz || s.ek || id === 'ozel' || (s.anahtarIstege && s.model) || (await this.anahtar(id)))); }
  /** "sağlayıcı::model" seçimi için bağlantı; sağlayıcının anahtarı yoksa null. */
  async secilen(deger) {
    const n = String(deger || '').indexOf('::');
    if (n < 0) return null;
    const id = deger.slice(0, n), model = deger.slice(n + 2);
    if (!(await this.kullanilir(id))) return null;
    const s = this.saglayici(id), c = this.coz(id, model);
    return { ad: s.ad, base_url: s.baseUrl.replace(/\/+$/, ''), api_key: await this.anahtar(id), ...c, gorsel: this.gorselMi(id, c.model), baglam: this.baglamBoyu(id, c.model) };
  }

  /** Ek iş ve iş bölümü için elle seçilen model; yerel kipin dışında kalıyorsa null. */
  async isSecilen(deger) {
    const [id, model] = String(deger || '').split(/::(.*)/s);
    return model && this.gidebilir(id, model) ? this.secilen(deger).catch(() => null) : null;
  }

  /** İstek atmaya hazır bağlantı bilgisi. */
  async baglanti(id = this.v.saglayici) {
    const s = this.saglayici(id);
    if (s.kaldirildi) throw new Error(KALDIRILDI);
    if (s.yerel) throw new Error(`${s.ad} bir API değildir; bu iş için Ayarlar > Model ve API bölümünden API kullanan bir sağlayıcı seçin.`);
    const oto = s.model === 'otomatik';
    const c = oto ? { model: yonlendir.sec(this.v.calisma === 'kod' ? 'kod' : 'genel', this.secilebilir(id)) } : this.coz(id, s.model);
    return { ad: s.ad, base_url: (s.baseUrl || '').replace(/\/+$/, ''), api_key: await this.anahtar(id), ...c, gorsel: oto ? this.gorselMi(id, c.model) : !!s.gorsel, baglam: this.baglamBoyu(id, c.model) };
  }

  async hazirMi() {
    const s = this.saglayici();
    if (s.kaldirildi) return false;
    if (s.yerel) { const d = await yerel.durum(s.id, s.program); return d.kurulu && d.oturum; }
    return !!(s.baseUrl && s.model && (s.anahtarsiz || s.anahtarIstege || s.id === 'ozel' || s.ek || (await this.anahtar())));
  }

  /** Sağlayıcının model kataloğu: sunucudan alınan liste, yoksa bilinen adlar. */
  katalog(id) {
    const s = this.saglayici(id);
    const ek = this.v.ekModeller[id] || [], l = s.katalog?.length ? s.katalog : id === 'evren' ? yonlendir.EVREN : s.modeller.map((m) => ({ id: m }));
    return [...ek, ...l.filter((m) => !ek.some((x) => x.id === m.id))];
  }

  /** Ek işlerin gideceği sağlayıcı. Anahtarı yoksa ana API'ye, o da yoksa null'a düşer; yerel program varken ücretli API'ye geçilmez. */
  async yardimciSaglayici() {
    const y = this.v.yardimci, ana = this.saglayici();
    if (y.acik || ana.yerel) {
      const s = this.saglayici(y.saglayici);
      if (!s.yerel && this.gidebilir(s.id) && s.baseUrl && (s.anahtarsiz || s.ek || (await this.anahtar(s.id)))) return s.id;
    }
    return ana.yerel ? null : ana.id;
  }

  /** Göreve (metin, gorsel, ocr, ses) uygun bağlantı veya null. */
  async gorevBaglanti(gorev) {
    const sec = await this.isSecilen(this.v.yardimci.modeller[gorev]);
    if (sec) return { ...sec, gorsel: gorev === 'gorsel' };
    const id = await this.yardimciSaglayici();
    if (!id) return null;
    // Bellekte tek model dursun: yerel ana model yapabildiği ek işi kendisi yapar.
    if (id === this.v.saglayici && this.yerelde && ['metin', 'gorsel'].includes(gorev) && !this.v.yardimci.modeller[gorev]) {
      const b = await this.baglanti();
      if (b.model && (gorev === 'metin' || b.gorsel)) return { ...b, yonerge: undefined, gorsel: gorev === 'gorsel' };
    }
    const s = this.saglayici(id), elle = String(this.v.yardimci.modeller[gorev] || '').includes('::') ? '' : this.v.yardimci.modeller[gorev];
    const model = yonlendir.sec(gorev, this.secilebilir(id), id === this.v.yardimci.saglayici ? elle : '') || (gorev === 'metin' || (gorev === 'gorsel' && s.gorsel) ? (s.model === 'otomatik' ? '' : this.coz(id, s.model).model) : '');
    if (!model || model === 'otomatik') {
      // OCR modeli olmayan sağlayıcıda yazıyı görsel anlayan model okur.
      const g = gorev === 'ocr' && await this.gorevBaglanti('gorsel');
      return g ? { ...g, sohbetle: true } : null;
    }
    return { ad: s.ad, base_url: s.baseUrl.replace(/\/+$/, ''), api_key: await this.anahtar(id), model, gorsel: gorev === 'gorsel' };
  }

  /** Tek ekran kartı aynı anda birkaç modeli hızlandırmaz; yerel kipte iş bölümü ancak API'ye izin verilince çalışır. */
  get ekipAcik() { return !!this.v.ekip.acik && (!this.yerelde || !!this.v.yerelDisari); }

  /** İş bölümünde modellerin alınacağı sağlayıcı ve kataloğu; yoksa null. */
  async ekipKaynagi() {
    const id = this.ekipAcik ? await this.yardimciSaglayici() : null;
    return id && (await this.kullanilir(id)) ? { id, katalog: this.secilebilir(id) } : null;
  }

  /** Skill'in llm() çağrısı: ana sağlayıcı ek işlerinkiyle aynıysa sohbet modeli, değilse ek iş modeli. */
  async skillBaglanti() {
    const id = await this.yardimciSaglayici();
    if (!id) return null;
    return id === this.v.saglayici ? this.baglanti() : this.gorevBaglanti('metin');
  }

  // ---------------------------------------------------------------- kullanım
  gun() { return new Date().toLocaleDateString('sv'); }
  kullanimEkle(ad, model, k, ana) {
    const g = (this.gunler[this.gun()] ||= {}), x = (g[`${ad} · ${model || 'varsayılan'}`] ||= { girdi: 0, onbellek: 0, cikti: 0 });
    for (const a of ['girdi', 'onbellek', 'cikti']) x[a] += Number(k[a]) || 0;
    if (ana) x.ana = true;
    for (const e of Object.keys(this.gunler).sort().slice(0, -60)) delete this.gunler[e];
    fs.writeFileSync(this.kullanimDosyasi, JSON.stringify(this.gunler));
  }
  bugunAna() { return Object.values(this.gunler[this.gun()] || {}).filter((x) => x.ana).reduce((t, x) => t + x.girdi + x.cikti, 0); }

  skillAyar(id) { return this.v.skill[id] || {}; }
  skillAyarYaz(id, yama) { this.v.skill[id] = { ...this.skillAyar(id), ...yama }; this.kaydet(); }
  async skillGizli(id, ad) { return (await this.kasa.get(`evren.skill.${id}.${ad}`)) || ''; }
  async skillGizliYaz(id, ad, d) {
    if (d) await this.kasa.store(`evren.skill.${id}.${ad}`, d); else await this.kasa.delete(`evren.skill.${id}.${ad}`);
  }
}

module.exports = { Ayarlar, SAGLAYICILAR, KALDIRILDI };
