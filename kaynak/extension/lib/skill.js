'use strict';
// Skill yöneticisi: bulma, etkinleştirme, çalıştırma, içe aktarma, dönüştürme, paketleme.
const fs = require('fs');
const os = require('os');
const path = require('path');
const { calistir } = require('./python');

const yeniMi = (a, b) => { const p = (x) => String(x).split('.').map((n) => parseInt(n, 10) || 0), [x, y] = [p(a), p(b)]; for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; };
const KIMLIK = /^[a-z0-9][a-z0-9-]{0,47}$/;
/** Yalnızca Windows'ta bulunan kütüphaneler Linux ve Mac'te aranmaz. */
const uygunMu = (p, win = process.platform === 'win32') => win || !/^(winrt[-_]|pywin32|pywinauto|comtypes)/i.test(p.trim());
const GEREKSINIM = /^[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9,._-]+\])?(\s*[<>=!~]=?=?\s*[\w.*]+(\s*,\s*[<>=!~]=?=?\s*[\w.*]+)*)?$/;

function onMadde(metin) {
  const m = /^---\s*\n([\s\S]*?)\n---\s*(?:\n|$)/.exec(metin.replace(/\r\n/g, '\n').replace(/^\uFEFF/, ''));
  const out = {};
  let k = null;
  for (const s of m ? m[1].split('\n') : []) {
    const e = /^([A-Za-z_][\w-]*):\s*(.*)$/.exec(s);
    if (e) {
      k = e[1];
      let d = e[2].trim();
      if (d.startsWith('"')) { try { d = JSON.parse(d); } catch { d = d.replace(/^"|"$/g, ''); } }
      else if (d.startsWith("'")) d = d.replace(/^'|'$/g, '').replace(/''/g, "'");
      out[k] = /^[>|]-?$/.test(d) ? '' : d;
    } else if (k && /^\s+\S/.test(s)) out[k] = `${out[k]} ${s.trim()}`.trim();
  }
  return { bilgi: out, govde: m ? metin.replace(/\r\n/g, '\n').slice(m[0].length) : metin };
}

class Skiller {
  /** @param guncelKlasor hazır skill'lerin uygulamanın kendi deposundan indirilmiş yeni sürümleri; yoksa hazır skill güncellenmez. */
  constructor({ ayarlar, python, hazirKlasor, klasor, kutuphaneler, guncelKlasor = '', belgeKlasoru = '' }) {
    Object.assign(this, { ayarlar, python, hazirKlasor, klasor, kutuphaneler, guncelKlasor, belgeKlasoru });
    this.liste = [];
    this.eksikBellek = new Map();
    fs.mkdirSync(klasor, { recursive: true });
    this.yenile();
  }

  yenile() {
    const out = [];
    for (const [kok, hazir] of [[this.hazirKlasor, true], [this.klasor, false]]) {
      for (const id of fs.existsSync(kok) ? fs.readdirSync(kok).sort() : []) {
        const klasor = path.join(kok, id);
        if (!KIMLIK.test(id) || !fs.existsSync(path.join(klasor, 'SKILL.md'))) continue;
        if (out.some((s) => s.id === id)) { this.paketAyariniBirak(out.find((s) => s.id === id)); continue; } // hazır skill'in adı ele geçirilemez
        const g = hazir && this.guncelOku(id, klasor);
        if (g) { out.push(g); continue; }
        try { out.push(this.oku(id, klasor, hazir)); } catch (e) {
          out.push({ id, klasor, hazir, baslik: id, aciklama: '', hata: `skill.json okunamadı: ${e.message}`, araclar: [], gereksinimler: [], ayarlar: [], izinler: [], etkin: false });
        }
      }
    }
    this.liste = out;
    this.eksikBellek.clear();
    return out;
  }

  /** Önceden paketten kurulan skill artık uygulamayla geliyor: "incelenmedi, kapalı, her seferinde sor" ayarı kalkar. Kullanıcı kendisi kapattıysa kapalı kalır. */
  paketAyariniBirak(s) {
    const a = this.ayarlar.skillAyar(s.id);
    if (!s.hazir || !a.kaynak) return;
    this.ayarlar.skillAyarYaz(s.id, { etkin: a.incelendi === false ? undefined : a.etkin, sor: undefined, incelendi: undefined, kaynak: undefined });
    const y = this.ayarlar.skillAyar(s.id);
    Object.assign(s, { etkin: y.etkin ?? !s.istegeBagli, sor: false, kaynak: '' });
  }

  /** Hazır skill'in indirilmiş sürümü uygulamayla gelenden yeniyse onu döndürür; değilse artık gereksizdir, silinir. */
  guncelOku(id, klasor) {
    const g = this.guncelKlasor && path.join(this.guncelKlasor, id);
    if (!g || !fs.existsSync(path.join(g, 'SKILL.md'))) return null;
    try {
      const s = this.oku(id, g, true), eski = JSON.parse(fs.readFileSync(path.join(klasor, 'skill.json'), 'utf8').replace(/^\uFEFF/, '')).surum || '0';
      if (yeniMi(s.surum, eski)) return { ...s, asil: String(eski) };
      fs.rmSync(g, { recursive: true, force: true });
    } catch { /* bozuk indirme: uygulamayla gelen sürüm kullanılır */ }
    return null;
  }

  /** Doğrulanmış paketi hazır skill'in yerine geçirir. Eskisi ancak yenisi tam kopyalanınca silinir. */
  hazirGuncelle(aday) {
    const s = this.bul(aday.id);
    if (!s.hazir || !this.guncelKlasor) throw new Error('Bu skill güncellenemiyor.');
    const hedef = path.join(this.guncelKlasor, s.id), ara = path.join(this.guncelKlasor, `${s.id}.yeni`);
    fs.rmSync(ara, { recursive: true, force: true });
    fs.cpSync(aday.klasor, ara, { recursive: true });
    const y = this.oku(s.id, ara, true);
    if (!yeniMi(y.surum, s.surum || '0')) { fs.rmSync(ara, { recursive: true, force: true }); throw new Error('Paketin içindeki sürüm kurulu olandan yeni değil. Kurulmadı.'); }
    fs.rmSync(hedef, { recursive: true, force: true });
    fs.renameSync(ara, hedef);
    this.yenile();
    return this.bul(s.id);
  }

  /** Uygulamayla gelen sürüme döner. */
  asilaDon(id) {
    if (this.bul(id).asil) fs.rmSync(path.join(this.guncelKlasor, id), { recursive: true, force: true });
    this.yenile();
    return this.bul(id);
  }

  oku(id, klasor, hazir) {
    const { bilgi, govde } = onMadde(fs.readFileSync(path.join(klasor, 'SKILL.md'), 'utf8'));
    const mj = path.join(klasor, 'skill.json');
    const m = fs.existsSync(mj) ? JSON.parse(fs.readFileSync(mj, 'utf8').replace(/^\uFEFF/, '')) : {};
    const a = this.ayarlar.skillAyar(id);
    const dizi = (x) => (Array.isArray(x) ? x : []);
    const kisa = (x, n) => (typeof x === 'string' ? x.trim().slice(0, n) : ''), k = m.kurulum, istegeBagli = m.istegeBagli === true;
    return {
      id, klasor, hazir, govde,
      baslik: String(m.baslik || bilgi.name || id), aciklama: String(bilgi.description || m.aciklama || ''),
      surum: String(m.surum || bilgi.version || ''), yazar: String(m.yazar || ''), simge: /^[a-z-]+$/.test(m.simge || '') ? m.simge : 'extensions',
      gereksinimler: dizi(m.gereksinimler).map(String), izinler: dizi(m.izinler), ayarlar: dizi(m.ayarlar).filter((x) => /^\w+$/.test(x?.ad)),
      araclar: dizi(m.araclar).filter((x) => x?.ad && x?.dosya && (x.fonksiyon || x.tur === 'betik')),
      // boş sohbet ekranında gösterilen örnek istemler
      ornekler: dizi(m.ornekler).map((x) => ({ kategori: kisa(x?.kategori, 80), baslik: kisa(x?.baslik, 80), istek: kisa(x?.istek, 4000) })).filter((x) => x.baslik && x.istek).slice(0, 40),
      // İsteğe bağlı skill kapalı gelir. kurulum: kutu işaretlenince çalışan hazırlık ve kutunun yanındaki açıklamalar.
      istegeBagli, kurulum: k?.dosya && k.hazirla ? { dosya: String(k.dosya), hazirla: String(k.hazirla), kaldir: kisa(k.kaldir, 60), sure: Number(k.sure) || 3600, ne: kisa(k.ne, 400), nasil: kisa(k.nasil, 400), boyut: kisa(k.boyut, 200), gizlilik: kisa(k.gizlilik, 400) } : null,
      etkin: a.etkin ?? (hazir && !istegeBagli), sor: a.sor ?? !hazir, kaynak: a.kaynak || '',
    };
  }

  bul(id) {
    const s = this.liste.find((x) => x.id === id);
    if (!s) throw new Error(`'${id}' adlı skill yok.`);
    return s;
  }

  etkinler() { this.liste.forEach((s) => { const a = this.ayarlar.skillAyar(s.id); s.etkin = a.etkin ?? (s.hazir && !s.istegeBagli); s.sor = a.sor ?? !s.hazir; }); return this.liste.filter((s) => s.etkin && !s.hata); }

  /** Modele verilecek araç şemaları: ad -> {skill, arac, sema}. */
  aracHaritasi(ayrilmis = new Set()) {
    const h = new Map();
    for (const s of this.etkinler()) {
      for (const a of s.araclar) {
        let ad = String(a.ad).replace(/[^\w-]/g, '_').slice(0, 60);
        if (h.has(ad) || ayrilmis.has(ad)) ad = `${s.id.replace(/-/g, '_')}_${ad}`.slice(0, 64);
        const p = a.parametreler?.type === 'object' ? a.parametreler : { type: 'object', properties: {} };
        h.set(ad, { skill: s, arac: a, sema: { type: 'function', function: { name: ad, description: String(a.aciklama || s.aciklama).slice(0, 1000), parameters: p } } });
      }
    }
    return h;
  }

  kutuphane(id) { return path.join(this.kutuphaneler, id); }

  async eksikler(s) {
    const gereken = s.gereksinimler.filter((p) => uygunMu(p));
    if (!gereken.length) return [];
    if (!this.eksikBellek.has(s.id)) {
      const r = await this.python.betik('evren_paket.py', { eylem: 'eksik', gereksinimler: gereken, kutuphane: this.kutuphane(s.id) });
      this.eksikBellek.set(s.id, r.eksik);
    }
    return this.eksikBellek.get(s.id);
  }

  async kutuphaneKur(s, paketler, { cikti, sinyal } = {}) {
    const kotu = paketler.find((p) => !GEREKSINIM.test(p.trim()));
    if (kotu) throw new Error(`Geçersiz kütüphane adı: ${kotu}`);
    const hedef = this.kutuphane(s.id);
    fs.mkdirSync(hedef, { recursive: true });
    const r = await calistir(this.python.yol(), ['-I', '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input',
      '--upgrade', '--target', hedef, '--', ...paketler.map((p) => p.trim())], { cikti, sinyal, sure: 1800000 });
    this.eksikBellek.delete(s.id);
    if (r.kod !== 0) throw new Error('Kütüphane kurulamadı: ' + (r.neden === 'iptal' ? 'durduruldu' : r.err.trim().split('\n').slice(-3).join(' ')));
  }

  async ayarDegerleri(s) {
    const a = this.ayarlar.skillAyar(s.id).ayarlar || {};
    const out = {};
    for (const x of s.ayarlar) {
      // Hazır skill'ler "Model ekle" sayfasındaki Hugging Face anahtarını kullanabilir; dışarıdan gelen skill'lere verilmez.
      const d = x.gizli ? (await this.ayarlar.skillGizli(s.id, x.ad)) || (s.hazir && x.ad === 'HF_TOKEN' ? await this.ayarlar.anahtar('huggingface') : '') : a[x.ad] ?? x.varsayilan;
      if (d !== undefined && d !== '') out[x.ad] = d;
    }
    return out;
  }

  async calistir(s, arac, args, { calismaKlasoru, ciktiKlasoru, sinyal, cikti, sure, sinir, turbo }) {
    const y = await this.python.betik('evren_runner.py', {
      skill_klasoru: s.klasor, kutuphane: this.kutuphane(s.id), arac, args, sinir,
      llm: s.izinler.includes('llm') ? await this.ayarlar.skillBaglanti() : null,
      baglam: { calisma_klasoru: calismaKlasoru, cikti_klasoru: ciktiKlasoru, belge_klasoru: this.belgeKlasoru, ayarlar: await this.ayarDegerleri(s), turbo: !!turbo,
        gorevler: s.izinler.includes('llm') ? Object.fromEntries(await Promise.all(['metin', 'gorsel', 'ocr', 'ses', 'konusma', 'siralama'].map(async (g) => [g, await this.ayarlar.gorevBaglanti(g)]))) : {} },
    }, { cwd: calismaKlasoru, sinyal, cikti: (d, t) => t === 'err' && cikti?.(d), sure: sure || (Number(arac.sure) || 900) * 1000 });
    return y;
  }

  /** Kutusu işaretlenen skill'in kütüphanesini ve modelini indirir. Skill'i açmaz; hata olursa kapalı kalır. */
  async hazirla(s, { calismaKlasoru, cikti, sinyal } = {}) {
    if (!s.kurulum) return '';
    const eksik = await this.eksikler(s);
    if (eksik.length) { cikti?.('Kütüphaneler indiriliyor'); await this.kutuphaneKur(s, eksik, { sinyal }); }
    return this.kurulumCalistir(s, s.kurulum.hazirla, { calismaKlasoru, cikti, sinyal });
  }

  /** İndirilen modeli, skill'in tuttuğu verileri ve kütüphanelerini siler. */
  async indirileniSil(s, secenek) {
    const sonuc = s.kurulum?.kaldir ? await this.kurulumCalistir(s, s.kurulum.kaldir, secenek) : '';
    fs.rmSync(this.kutuphane(s.id), { recursive: true, force: true });
    this.eksikBellek.delete(s.id);
    return sonuc;
  }

  async kurulumCalistir(s, fonksiyon, { calismaKlasoru, cikti, sinyal } = {}) {
    const klasor = calismaKlasoru || os.tmpdir();
    const y = await this.calistir(s, { ad: fonksiyon, dosya: s.kurulum.dosya, fonksiyon }, {}, { calismaKlasoru: klasor, ciktiKlasoru: fs.mkdtempSync(path.join(os.tmpdir(), 'evren-kur-')), cikti, sinyal, sure: s.kurulum.sure * 1000 });
    if (!y.ok) throw new Error(String(y.hata).replace(/^\w+(Error|Exception): /, '').replace(/ \([\w.-]+:\d+\)$/, ''));
    return y.sonuc;
  }

  dosyaYolu(s, goreli) {
    const p = path.resolve(s.klasor, String(goreli));
    if (!p.startsWith(s.klasor + path.sep)) throw new Error('Dosya skill klasörünün dışında.');
    return p;
  }

  denetle(klasor) { return this.python.betik('evren_paket.py', { eylem: 'denetle', klasor }); }
  paketle(s, hedef) { return this.python.betik('evren_paket.py', { eylem: 'paketle', klasor: s.klasor, hedef }); }
  incele(yollar) { return this.python.betik('evren_donustur.py', { eylem: 'incele', yollar }); }

  async taslakKaydet(taslak) {
    if (!KIMLIK.test(taslak.id || '')) throw new Error('Skill kimliği küçük harf, rakam ve tire içermeli.');
    if (this.liste.some((s) => s.id === taslak.id)) throw new Error(`'${taslak.id}' adlı bir skill zaten var.`);
    const kotu = (taslak.gereksinimler || []).find((p) => !GEREKSINIM.test(p));
    if (kotu) throw new Error(`Geçersiz kütüphane adı: ${kotu}`);
    await this.python.betik('evren_donustur.py', { eylem: 'yaz', taslak, hedef: path.join(this.klasor, taslak.id) });
    this.ayarlar.skillAyarYaz(taslak.id, { etkin: true, sor: false, kaynak: 'Python kodundan dönüştürüldü' });
    this.yenile();
    return this.bul(taslak.id);
  }

  bosOlustur(id, baslik) {
    if (!KIMLIK.test(id) || this.liste.some((s) => s.id === id)) throw new Error('Bu ad kullanılamıyor. Küçük harf, rakam ve tire kullanın.');
    const k = path.join(this.klasor, id);
    fs.mkdirSync(path.join(k, 'scripts'), { recursive: true });
    const fn = id.replace(/-/g, '_');
    fs.writeFileSync(path.join(k, 'SKILL.md'), `---\nname: ${id}\ndescription: ${JSON.stringify(baslik + ' için kullanılır.')}\n---\n\n# ${baslik}\n\nModelin bu skill'i ne zaman ve nasıl kullanacağını buraya yazın.\n`);
    fs.writeFileSync(path.join(k, 'scripts', fn + '.py'), `"""${baslik}"""\nfrom evren_sdk import cikti_yolu\n\n\ndef ${fn}(metin: str) -> str:\n    """Bu aracın ne yaptığını tek cümleyle yazın."""\n    hedef = cikti_yolu("sonuc", "txt")\n    hedef.write_text(metin, encoding="utf-8")\n    return f"Kaydedildi: {hedef}"\n`);
    fs.writeFileSync(path.join(k, 'skill.json'), JSON.stringify({
      surum: '1.0.0', baslik, yazar: '', simge: 'extensions', gereksinimler: [], izinler: [], ayarlar: [],
      araclar: [{ ad: fn, aciklama: 'Bu aracın ne yaptığını tek cümleyle yazın.', dosya: `scripts/${fn}.py`, fonksiyon: fn,
        parametreler: { type: 'object', properties: { metin: { type: 'string', description: 'Kaydedilecek metin' } }, required: ['metin'] } }],
    }, null, 2));
    this.ayarlar.skillAyarYaz(id, { etkin: true, sor: false, kaynak: 'Bu bilgisayarda oluşturuldu' });
    this.yenile();
    return this.bul(id);
  }

  /** Dosya, klasör veya adresten geçici klasöre açar: {gecici, skiller, py}. */
  async getir(kaynak, sinyal) {
    const gecici = fs.mkdtempSync(path.join(os.tmpdir(), 'evren-skill-'));
    let yerel = kaynak;
    if (/^https?:/i.test(kaynak)) {
      const { adres, alt, ad } = indirmeAdresi(kaynak);
      const y = await fetch(adres, { signal: sinyal || AbortSignal.timeout(120000) });
      if (!y.ok) throw new Error(`İndirilemedi (${y.status}): ${adres}`);
      if (Number(y.headers.get('content-length')) > 2e8) throw new Error('Dosya 200 MB sınırını aşıyor.');
      const veri = Buffer.from(await y.arrayBuffer());
      yerel = path.join(gecici, ad);
      fs.writeFileSync(yerel, veri);
      if (/\.py$/i.test(ad)) return { gecici, skiller: [], py: [yerel] };
      if (veri.subarray(0, 2).toString() !== 'PK') throw new Error('Bu adres bir skill paketi (.zip, .evrenskill), .py dosyası veya GitHub deposu değil.');
      const r = await this.python.betik('evren_paket.py', { eylem: 'ac', kaynak: yerel, gecici: path.join(gecici, 'acik') });
      if (alt) {
        const uy = (p) => p.replace(/\\/g, '/').includes('/' + alt + '/') || p.replace(/\\/g, '/').endsWith('/' + alt);
        r.skiller = r.skiller.filter((s) => uy(s.klasor)); r.py = r.py.filter(uy);
      }
      return { gecici, ...r };
    }
    if (/\.py$/i.test(yerel)) return { gecici, skiller: [], py: [yerel] };
    return { gecici, ...(await this.python.betik('evren_paket.py', { eylem: 'ac', kaynak: yerel, gecici: path.join(gecici, 'acik') })) };
  }

  /** Açılmış bir skill'i kurar. Kullanıcı inceleyip açana kadar kapalı kalır. */
  kur(aday, kaynak, guncelle = false) {
    const temel = KIMLIK.test(aday.id) ? aday.id : 'skill';
    let id = temel;
    if (guncelle && !this.bul(id).hazir) fs.rmSync(this.bul(id).klasor, { recursive: true, force: true });
    else for (let n = 2; this.liste.some((s) => s.id === id); n++) id = `${temel.slice(0, 44)}-${n}`;
    fs.cpSync(aday.klasor, path.join(this.klasor, id), { recursive: true });
    this.ayarlar.skillAyarYaz(id, { etkin: false, sor: true, incelendi: false, kaynak });
    this.yenile();
    return this.bul(id);
  }

  sil(s) {
    if (s.hazir) throw new Error('Hazır skill silinemez, kapatılabilir.');
    fs.rmSync(s.klasor, { recursive: true, force: true });
    fs.rmSync(this.kutuphane(s.id), { recursive: true, force: true });
    for (const a of s.ayarlar) if (a.gizli) this.ayarlar.skillGizliYaz(s.id, a.ad, '');
    delete this.ayarlar.v.skill[s.id];
    this.ayarlar.kaydet();
    this.yenile();
  }
}

/** GitHub sayfa adreslerini indirme adresine çevirir. */
function indirmeAdresi(a) {
  const u = new URL(a);
  if (u.protocol !== 'https:') throw new Error('Yalnızca https adresleri desteklenir.');
  const p = u.pathname.split('/').filter(Boolean);
  if (u.hostname === 'github.com' && p.length >= 2) {
    const [sahip, depoHam, tur, dal, ...alt] = p;
    const depo = depoHam.replace(/\.git$/, '');
    if (tur === 'blob' && alt.length) return { adres: `https://raw.githubusercontent.com/${sahip}/${depo}/${dal}/${alt.join('/')}`, ad: alt.at(-1) };
    if (!tur || tur === 'tree') return { adres: `https://codeload.github.com/${sahip}/${depo}/zip/${dal || 'HEAD'}`, alt: decodeURIComponent(alt.join('/')), ad: `${depo}.zip` };
  }
  const ad = decodeURIComponent(p.at(-1) || 'skill.zip').replace(/[^\w.-]/g, '_');
  return { adres: u.href, ad: /\.(py|zip|evrenskill)$/i.test(ad) ? ad : ad + '.zip' };
}

module.exports = { Skiller, yeniMi, onMadde, indirmeAdresi, GEREKSINIM };
