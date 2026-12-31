'use strict';
// debug.md: her çalışmada hangi iş yapıldı, hangisi neden yapılamadı, ne kadar sürdü.
// Yalnızca bu bilgisayarda durur. İstek ve yanıt metni, belge içeriği, anahtar ve parola yazılmaz.
const fs = require('fs');
const os = require('os');
const path = require('path');

const SAKLA = 50;
const sure = (ms) => (ms < 1000 ? `${Math.round(ms)} ms` : ms < 60000 ? `${(ms / 1000).toFixed(1).replace('.', ',')} sn` : `${Math.floor(ms / 60000)} dk ${Math.round((ms % 60000) / 1000)} sn`);
const hucre = (t) => String(t ?? '').replace(/[\r\n]+/g, ' ').replace(/\|/g, '\\|').trim();
const saat = (t) => new Date(t).toLocaleTimeString('tr-TR');

/** Anahtar, parola, e-posta, adres sorgusu ve ev klasörü yolunu gizler; gizliler: bilinen anahtar değerleri. */
function temizle(t, gizliler = [], en = 300) {
  t = String(t ?? '').split(/\nÇıktı:/)[0];
  for (const g of gizliler) if (g && g.length > 3) t = t.split(g).join('[gizli]');
  const ev = os.homedir();
  if (ev.length > 3) t = t.split(ev).join('~').split(ev.replace(/\\/g, '\\\\')).join('~').split(ev.replace(/\\/g, '/')).join('~');
  t = t.replace(/([A-Za-z]:\\+Users\\+|\/home\/|\/Users\/)[^\\/\s"']+/g, '~')
    .replace(/(https?:\/\/)[^\s/@"']*@/g, '$1').replace(/(https?:\/\/[^\s?#"')]+)[?#][^\s"')]*/g, '$1')
    .replace(/\b(bearer|basic)\s+[^\s"',]+/gi, '$1 [gizli]')
    .replace(/((?:api[_-]?key|anahtar|token|belirte[cç]|parola|[sş]ifre|password|passwd|pwd|secret)["']?\s*[:=]\s*)("[^"]*"|'[^']*'|[^\s,;]+)/gi, '$1[gizli]')
    .replace(/\b(sk|pk|gsk|xai|csk|ghp|gho|github_pat|hf|AIza)[-_]?[A-Za-z0-9_-]{12,}/g, '[gizli]')
    .replace(/[\w.+-]+@[\w-]+\.[\w.-]+/g, '[e-posta]')
    .replace(/[A-Za-z0-9+/_=-]{40,}/g, (x) => (/\d/.test(x) && /[A-Za-z]/.test(x) && !x.includes('/') ? '[gizli]' : x))
    .replace(/\s+/g, ' ').trim();
  return t.length > en ? t.slice(0, en) + '…' : t;
}

/** Araç girdisinden yalnızca işi tanıtan kısım: dosya adı, programın adı, site veya skill. */
function konu(ad, a = {}) {
  if (typeof a === 'string') try { a = JSON.parse(a); } catch { return ''; }
  if (!a || typeof a !== 'object') return '';
  if (typeof a.komut === 'string') return path.basename((a.komut.trim().match(/^"([^"]+)"|^\S+/) || [''])[0].replace(/"/g, '')).slice(0, 40);
  const d = a.yol ?? a.dosya ?? a.belge ?? a.proje;
  if (typeof d === 'string' && d.length < 400) return d.split(/[\\/]/).pop().slice(0, 80) || '.';
  if (Array.isArray(a.dosyalar)) return `${a.dosyalar.length} dosya`;
  if (typeof a.url === 'string') try { return new URL(a.url).host; } catch { return ''; }
  if (typeof a.depo === 'string') return a.depo.replace(/^.*\//, '').slice(0, 60);
  if (/^[\w-]{1,64}$/.test(a.skill || '')) return a.skill;
  return '';
}

class Kayit {
  /** @param o { depo, acik, bilgi: {surum, saglayici, model, kip, calisma, turbo, ekler}, gizliler } */
  constructor({ depo, bilgi, gizliler = [] }) {
    this.klasor = path.join(depo, 'debug'); this.gizliler = gizliler; this.bilgi = bilgi;
    this.bas = Date.now(); this.adimlar = []; this.notlar = []; this.plan = []; this.modeller = new Map(); this.durum = 'sürüyor';
    fs.mkdirSync(this.klasor, { recursive: true });
    this.id = `${new Date(this.bas).toLocaleString('sv').replace(' ', '_').replace(/:/g, '-')}-${Math.random().toString(36).slice(2, 6)}`;
    this.yaz();
    for (const f of fs.readdirSync(this.klasor).filter((x) => x.endsWith('.md')).sort().slice(0, -SAKLA)) fs.rmSync(path.join(this.klasor, f), { force: true });
  }

  t(x, en) { return temizle(x, this.gizliler, en); }

  /** @param a {tur:'model'|'araç', ad, konu, ms, bekleme, durum, hata} */
  adim(a) { this.adimlar.push({ zaman: Date.now(), ...a, konu: this.t(a.konu || '', 80), hata: a.hata ? this.t(a.hata) : '' }); this.yaz(); }
  not(tip, metin) { const m = this.t(metin); if (m && !this.notlar.some((n) => n.metin === m)) { this.notlar.push({ tip, metin: m }); this.yaz(); } }
  planYaz(p) { this.plan = p || []; }
  model(ad, k = {}) { const x = this.modeller.get(ad) || { n: 0, girdi: 0, onbellek: 0, cikti: 0 }; x.n++; for (const t of ['girdi', 'onbellek', 'cikti']) x[t] += Number(k[t]) || 0; this.modeller.set(ad, x); }
  bitir(durum) { this.durum = durum; this.son = Date.now(); this.yaz(); return this.id; }

  metin() {
    const b = this.bilgi, l = this.adimlar, top = (f) => l.filter((x) => !x.alt && f(x)).reduce((t, x) => t + x.ms, 0), bekleme = l.filter((x) => !x.alt).reduce((t, x) => t + (x.bekleme || 0), 0);
    const olan = l.filter((x) => x.tur === 'araç' && x.durum === 'bitti'), olmayan = l.filter((x) => x.durum !== 'bitti'), gecen = (this.son || Date.now()) - this.bas;
    const grup = new Map();
    for (const x of olan) { const g = grup.get(x.ad) || { n: 0, ms: 0, konu: new Set() }; g.n++; g.ms += x.ms; if (x.konu) g.konu.add(x.konu); grup.set(x.ad, g); }
    const satir = (x) => `| ${saat(x.zaman - x.ms - (x.bekleme || 0))} | ${x.tur} | ${x.alt ? '↳ ' : ''}${hucre(this.t(x.ad))} | ${hucre(x.konu)} | ${sure(x.ms)} | ${x.bekleme > 500 ? sure(x.bekleme) : ''} | ${{ bitti: 'yapıldı', red: 'izin verilmedi', hata: 'hata', durdu: 'durduruldu' }[x.durum] || x.durum} |`;
    return [
      `# NogAi Studio çalışma raporu`, '',
      `- Başlangıç: ${new Date(this.bas).toLocaleString('tr-TR')}`, `- Sonuç: ${this.durum}`, `- Toplam süre: ${sure(gecen)}`,
      `- Zamanın dağılımı: model ${sure(top((x) => x.tur === 'model'))}, araçlar ${sure(top((x) => x.tur === 'araç'))}, sizin onayınızı bekleme ${sure(bekleme)}`,
      `- Model: ${this.t(b.saglayici)}${b.model ? ` · ${this.t(b.model)}` : ''}`, `- Kip: ${b.kip}, düzen: ${b.calisma}, Turbo: ${b.turbo ? 'açık' : 'kapalı'}`,
      `- Eklenen dosya: ${b.ekler?.length ? b.ekler.join(', ') : 'yok'}`, `- Sürüm: NogAi Studio ${b.surum}, ${os.type()} ${os.release()}, ${os.arch()}, ${Math.round(os.totalmem() / 2 ** 30)} GB bellek`, '',
      '## Yapılan işler', '', ...(grup.size ? [...grup].map(([ad, g]) => `- ${ad}${g.n > 1 ? ` (${g.n} kez)` : ''}, ${sure(g.ms)}${g.konu.size ? `: ${[...g.konu].slice(0, 8).join(', ')}${g.konu.size > 8 ? ' …' : ''}` : ''}`) : ['- Araç kullanılmadı.']), '',
      '## Yapılamayan işler', '', ...(olmayan.length ? olmayan.map((x) => `- ${x.ad}${x.konu ? ` (${x.konu})` : ''}: ${x.durum === 'red' ? 'izin verilmedi' : x.durum === 'durdu' ? 'durduruldu' : x.hata || 'hata'}`) : ['- Hata veren adım yok.']),
      ...this.notlar.map((n) => `- ${n.tip === 'hata' ? 'Hata' : 'Bilgi'}: ${n.metin}`), '',
      ...(this.plan.length ? ['## Plan', '', ...this.plan.map((p) => `- [${p.durum === 'bitti' ? 'x' : ' '}] ${this.t(p.metin, 120)}${p.durum === 'suruyor' ? ' (yarım kaldı)' : ''}`), ''] : []),
      '## En uzun süren adımlar', '', ...(l.length ? [...l].sort((x, y) => y.ms - x.ms).slice(0, 10).map((x, i) => `${i + 1}. ${sure(x.ms)}: ${x.ad}${x.konu ? ` (${x.konu})` : ''}`) : ['- Yok']), '',
      '## Bütün adımlar', '', '| Saat | Tür | İş | Konu | Süre | Onay beklemesi | Sonuç |', '|---|---|---|---|---|---|---|', ...l.map(satir), '',
      ...(this.modeller.size ? ['## Kullanılan modeller', '', '| Model | Çağrı | Girdi | Önbellekten | Çıktı |', '|---|---|---|---|---|', ...[...this.modeller].map(([ad, x]) => `| ${hucre(this.t(ad))} | ${x.n} | ${x.girdi} | ${x.onbellek} | ${x.cikti} |`), ''] : []),
      '_Bu dosya yalnızca bilgisayarınızda oluşturuldu ve hiçbir yere gönderilmedi. İsteğinizin metni, yanıtlar, belge içerikleri ve anahtarlar yazılmaz; dosya adları yazılır._', '',
    ].join('\n');
  }

  yaz() { try { fs.writeFileSync(path.join(this.klasor, this.id + '.md'), this.metin()); } catch { /* disk dolu olsa da çalışma sürsün */ } }
}

const gecerli = (id) => /^[\w-]{10,60}$/.test(id);
function oku(depo, id) {
  if (!gecerli(String(id))) throw new Error('Geçersiz rapor.');
  const f = path.join(depo, 'debug', id + '.md');
  if (!fs.existsSync(f)) throw new Error(`Bu rapor artık yok; son ${SAKLA} rapor saklanır.`);
  return fs.readFileSync(f, 'utf8');
}
function hepsi(depo, n = 20) {
  const k = path.join(depo, 'debug'), l = fs.existsSync(k) ? fs.readdirSync(k).filter((x) => x.endsWith('.md')).sort().reverse().slice(0, n) : [];
  return l.map((f) => fs.readFileSync(path.join(k, f), 'utf8')).join('\n\n---\n\n');
}
const sil = (depo) => fs.rmSync(path.join(depo, 'debug'), { recursive: true, force: true });

module.exports = { Kayit, temizle, konu, oku, hepsi, sil };
