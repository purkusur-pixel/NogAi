'use strict';
// Turbo modu: hangi işlerin yine de sorulacağı ve tur başındaki klasör yedeği.
// Komut denetimi bilinen riskleri yakalar, tam bir yalıtım değildir; bu yüzden değişebilecek dosyaların yedeği alınır.
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const P = path;

const ATLA = new Set(['node_modules', '.venv', 'venv', '__pycache__', '.pytest_cache', '.next', 'dist', 'target']);
const TEK = 50e6, TOPLAM = 500e6, ADET = 8000, SAKLA = 10;

const KURAL = [
  [/(^|[\s;&|(@"'\\/])(rm|rmdir|rd|del|erase|unlink|shred|remove-item|ri|diskpart|mkfs\S*|cipher)(\.exe)?(?=$|[\s"'/])/i, 'silme komutu içeriyor'],
  [/\bformat(\.com)?\s+[a-z]:/i, 'diski biçimlendiriyor'],
  [/\b(clear-content|clear-recyclebin|robocopy\b.*\/(mir|purge|move)|rsync\b.*--delete|find\b.*-delete|truncate)\b/i, 'toplu silme yapabilir'],
  [/\bgit\b.*\b(clean|reset\s+--hard|checkout\s+(--|\.)|restore|filter-branch|push|branch\s+-D|stash\s+(drop|clear)|remote\s+(add|set-url))/i, 'Git geçmişini değiştirebilir veya dışarıya gönderebilir'],
  [/\b(drop\s+(database|table|schema)|truncate\s+table|delete\s+from|flushall|dropdatabase|manage\.py\s+flush)\b/i, 'veritabanından veri silebilir'],
  [/\b(npm|pnpm|yarn|cargo|dotnet\s+nuget|gem|twine|poetry|uv|flit|docker|podman|helm|vsce|ovsx)\b.*\b(publish|push|upload|login|deploy|unpublish)\b/i, 'dışarıya yayımlıyor'],
  [/(^|[\s;&|(])(gh|vercel|netlify|firebase|flyctl|fly|heroku|railway|wrangler|az|aws|gcloud|kubectl|terraform|ansible\S*)(\.exe|\.cmd)?\s/i, 'uzak bir hizmette değişiklik yapabilir veya ücret doğurabilir'],
  [/(^|[\s;&|(])(ssh|scp|sftp|ftp|telnet|nc|ncat|rsync|plink|pscp|sendmail|mail|send-mailmessage)(\.exe)?\s/i, 'başka bir bilgisayara bağlanıyor'],
  [/\b(curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|bitsadmin|certutil)\b/i, 'internete istek gönderiyor'],
  [/(^|[\s;&|(])(sudo|su|runas|reg|regedit|sc|net|netsh|schtasks|setx|takeown|icacls|attrib|shutdown|bcdedit|wmic|taskkill|stop-process|kill|pkill|killall|systemctl|crontab|chown|chmod|winget|choco|scoop|apt|apt-get|dnf|brew|msiexec|set-executionpolicy|start-process)(\.exe)?(\s|$)/i, 'bilgisayarın kendisini etkiliyor'],
  [/-e(nc|ncodedcommand|c)?\s+[A-Za-z0-9+/=]{16,}|frombase64string|\b(iex|invoke-expression|eval)\b|\|\s*(ba|z|da)?sh\b|\|\s*(python|node|powershell|pwsh|cmd)/i, 'ne çalıştıracağı komuttan anlaşılmıyor'],
  [/\b(perl|ruby|php|powershell|pwsh)(\.exe)?"?\s.*-(c|e|command|r|-eval)\b/i, 'satır içinde kod çalıştırıyor'],
  [/\b(rmtree|os\.(remove|unlink|rmdir)|rmSync|unlinkSync|send2trash|smtplib|requests\.(post|put|delete))\b/i, 'satır içindeki kod dosya silebilir veya veri gönderebilir'],
];
// Yalnızca bu bilgisayardaki siteye bakan istek ve kurulu yorumlayıcının tam yolu risk sayılmaz.
const _secenek = String.raw`(-[sSifIkLv]+|-m\s+\d+|--max-time\s+\d+|-X\s+(GET|POST|PUT|PATCH)|(-H|-d|--data|--json)\s+("[^"\`$%|&;<>@]*"|'[^'\`$%|&;<>@]*')|-o\s+nul|-o\s+\/dev\/null)`;
const YEREL_ISTEK = new RegExp(String.raw`\bcurl(\.exe)?(\s+${_secenek})*\s+"?https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?(\/[^\s"&|;<>\`$]*)?"?(\s+${_secenek})*(?=\s*($|[&|;]|2?>\s*nul|2?>\s*\/dev\/null))`, 'gi');
const YORUMLAYICI = /"?[a-z]:\\[^"&|;<>]*?\\(python|pythonw|py|node|dotnet|git)\.exe"?(?=\s|$)/gi;

/** Hazır skill'lerin onay isteyen ama proje klasöründe kalan ve yedeği olan araçları: Turbo'da sorulmaz. */
const SERBEST = new Set(['site-kur/site_kur', 'site-kur/site_varlik_ekle', 'site-kur/site_veritabani_guncelle', 'site-kur/site_paketle', 'site-kur/paket_guncelle', 'site-kur/paket_ekle', 'site-kur/paket_geri_al',
  'matematik-grafik/python_ciz', 'matematik-grafik/kod_adimla', 'mcp-builder/mcp_dene', 'python-araclari/arac_kur', 'teknik-cizim/cizim_calistir', 'blender-model/model_calistir']);
function serbestArac(skill, arac, a, kok) {
  if (!skill.hazir || arac.tur === 'betik') return false;
  if (skill.id === 'site-kur' && arac.ad === 'site_tanit') return [a.baslat, ...[a.hazirla].flat()].filter(Boolean).every((k) => !riskliKomut(k, kok));
  if (skill.id === 'makine-ogrenmesi' && arac.ad === 'ml_kur') return !a.ekran_karti;      // ekran kartı sürümü birkaç GB
  if (skill.id === 'tarayici' && arac.ad === 'site_tara') return ACIK_SITE.test(String(a.url || ''));   // oturumsuz, yalnızca okur
  if (skill.id === 'dosya-duzenle' && arac.ad === 'dosya_uygula') return planIcinde(a.plan, kok);
  return SERBEST.has(`${skill.id}/${arac.ad}`);
}
const ACIK_SITE = /^https?:\/\/([a-z0-9-]+\.)+(?!local\b|lan\b|internal\b|home\b)[a-z]{2,}(\/[^\s]*)?$/i;
/** Taşıma planı yalnızca çalışma klasörünün içindeyse sorulmaz. */
function planIcinde(plan, kok) {
  if (!/^[\w-]+$/.test(String(plan))) return false;
  try {
    const j = JSON.parse(fs.readFileSync(P.join(kok, '.nogai', 'dosya-duzenle', `${plan}.json`), 'utf8'));
    // Plan dosyası sonradan değiştirilmiş olabilir: satırlar da klasörün içinde kalmalı.
    if (!Array.isArray(j.is) || j.is.some((s) => [s[0], s[1]].some((y) => typeof y !== 'string' || /^[\\/]|^[a-z]:|(^|[\\/])\.\.([\\/]|$)/i.test(y)))) return false;
    const k = fs.realpathSync.native(j.kok), g = P.relative(fs.realpathSync.native(kok), k);
    return !g.startsWith('..') && !P.isAbsolute(g);
  } catch { return false; }
}

// Yalnızca ekrana yazan, veri göndermeyen ve dosyaya kaydetmeyen herkese açık sayfa isteği. Değişken, yönlendirme ve boru içeren istek sorulur.
const OKUMA_ISTEK = /(?<=^|&&\s*)\s*curl(\.exe)?(\s+(-[sSfLIi]+|-m\s+\d+|--max-time\s+\d+))*\s+("https?:\/\/([a-z0-9-]+\.)+(?!local\b|lan\b|internal\b|home\b)[a-z]{2,}(\/[^\s"'|;<>`$%^\\]*)?"|https?:\/\/([a-z0-9-]+\.)+(?!local\b|lan\b|internal\b|home\b)[a-z]{2,}(\/[^\s"'|;<>`$%^\\&]*)?)(\s+(-[sSfLIi]+|-m\s+\d+|--max-time\s+\d+))*(?=\s*($|&&))/g;

/** Turbo açıkken bile sorulması gereken komutun nedeni; sakınca yoksa boş. */
function riskliKomut(komut, kok, WIN = process.platform === 'win32') {
  const k = String(komut).replace(YEREL_ISTEK, ' ').replace(OKUMA_ISTEK, ' '), path = WIN ? P.win32 : P.posix;
  for (const [re, neden] of KURAL) if (re.test(k)) return neden;
  if (/(^|[\s"'=/\\])\.\.([\\/\s"']|$)|(^|[\s"'=])~|[$%](\{|env:)?(home|userprofile|appdata|localappdata|programdata|programfiles|systemroot|windir|temp|tmp|homepath|homedrive|public|onedrive)\b/i.test(k)) return 'çalışma klasörünün dışına uzanıyor';
  const norm = (x) => (WIN ? path.resolve(x).toLowerCase() : path.resolve(x)), icinde = (x) => norm(x) === norm(kok) || norm(x).startsWith(norm(kok) + path.sep);
  const yollar = (WIN ? k.replace(YORUMLAYICI, ' ') : k).match(WIN ? /[a-z]:[\\/][^"'<>|&;]*|\\\\[^\s"']+/gi : /(?<=^|[\s"'=>])\/[^\s"'<>|&;]+/g) || [];
  // Boşluklu yolun nerede bittiği bilinmez; klasörün kendisiyle başlaması yeter.
  if (yollar.some((y) => !(icinde(y.trim()) || (WIN && y.toLowerCase().startsWith(norm(kok) + path.sep) && !/[\\/]\.\./.test(y))) && !/^\/dev\/null$/.test(y))) return 'çalışma klasörünün dışına uzanıyor';
  return '';
}

/**
 * Sorulan komutta "bu sohbette hep izin ver" neyi kapsar: tek bir site veya klasör. Silme, yayımlama ve benzerlerinde null; onlar her seferinde sorulur.
 * @returns {{anahtar:string, ad:string}|null}
 */
function komutIzni(komut, kok, WIN = process.platform === 'win32') {
  const k = String(komut), path = WIN ? P.win32 : P.posix, neden = KURAL.filter(([re]) => re.test(k)).map((x) => x[1]);
  if (/[\r\n$%`^]/.test(k)) return null;
  if (neden.length === 1 && neden[0] === 'internete istek gönderiyor') {
    if (!/^\s*curl(\.exe)?\s[^|&;<>]*$/.test(k) || /\s(-[a-z]*[TFKoOx]|-X\s*(DELETE|PUT|PATCH)|--(upload-file|form|config|output|remote-name|proxy|request|next)\S*)|@/.test(k) || /delete/i.test(k)) return null;
    const url = k.match(/https?:\/\/[^\s"']+/gi) || [], alan = new Set(url.map((u) => { try { return new URL(u).hostname.toLowerCase(); } catch { return ''; } }));
    // Adresi şemasız yazılmış ikinci bir site gözden kaçmasın.
    const kalan = k.replace(/https?:\/\/[^\s"']+/gi, ' ').replace(/"[^"]*"|'[^']*'/g, ' ').trim().split(/\s+/).slice(1).filter((x) => !x.startsWith('-') && !/^(\d+|GET|POST)$/i.test(x));
    return alan.size === 1 && ![...alan][0].includes('@') && [...alan][0] && !kalan.length && !riskliKomut(k.replace(/https?:\/\/[^\s"']+/gi, ' ').replace(/curl(\.exe)?/g, ' '), kok, WIN) ? { anahtar: `komut:site:${[...alan][0]}`, ad: `${[...alan][0]} için` } : null;
  }
  if (neden.length) return null;
  const re = WIN ? /"[a-z]:[\\/][^"]*"|(?<=^|\s)[a-z]:[\\/][^\s"'<>|&;]*(?=\s|$)/gi : /"\/[^"]*"|(?<=^|\s)\/[^\s"'<>|&;]+(?=\s|$)/g;
  const norm = (x) => (WIN ? path.resolve(x).toLowerCase() : path.resolve(x)), ic = (x) => norm(x) === norm(kok) || norm(x).startsWith(norm(kok) + path.sep);
  const dis = (k.match(re) || []).map((x) => x.replace(/"/g, '')).filter((x) => !ic(x));
  if (!dis.length || dis.some((x) => /(^|[\\/])\.\.?([\\/]|$)|\.(exe|bat|cmd|com|ps1|vbs|msi|sh)$/i.test(x)) || riskliKomut(k.replace(re, ' x '), kok, WIN)) return null;
  const klasor = new Set(dis.map((x) => { let kl = path.extname(x) === ''; try { kl = fs.statSync(x).isDirectory(); } catch { /* henüz yok */ } return kl ? path.resolve(x) : path.dirname(path.resolve(x)); }));
  const y = [...klasor][0], ev = norm(os.homedir());
  // Disk kökü, ev klasörünün kendisi ve üstü, gizli klasörler ve sistem klasörleri için kalıcı izin verilmez.
  if (klasor.size !== 1 || path.dirname(y) === y || norm(y) === ev || ev.startsWith(norm(y) + path.sep) || /(^|[\\/])\.|[\\/](appdata|programdata|windows|program files[^\\/]*|startup|başlangıç)([\\/]|$)/i.test(y) || (!WIN && !/^\/(home|Users|mnt|media|Volumes)\/[^/]+\/./.test(y))) return null;
  return { anahtar: `komut:klasor:${norm(y)}`, ad: `${y} klasörü için` };
}

/**
 * Komut yalnızca çalışma klasöründeki adı açıkça yazılmış dosya ve klasörleri siliyorsa onların göreli yolları; başka her durumda null.
 * Joker, değişken, başka bir komut, bağ, .git ve klasörün kendisi kabul edilmez.
 */
function silinenler(komut, kok, WIN = process.platform === 'win32') {
  const yollar = [];
  if (/[\r\n]/.test(komut)) return null;
  let gercek; try { gercek = fs.realpathSync.native(kok); } catch { return null; }
  for (const parca of String(komut).replace(/\s2>\s*(nul|\/dev\/null)(?=\s*($|&&))/gi, ' ').split('&&')) {
    const m = (WIN ? /^\s*(del|erase|rd|rmdir)((?:\s+\/[a-z])*)\s+(.+?)\s*$/i : /^\s*(rm)((?:\s+-[rRfv]+)*)\s+(.+?)\s*$/).exec(parca);
    // del /s aynı adı bütün alt klasörlerde siler
    if (!m || (WIN && !(/^r/i.test(m[1]) ? /^(\s+\/[sq])*$/i : /^(\s+\/[qf])*$/i).test(m[2]))) return null;
    if (!/^(?:(?:"[^"]*"|[^\s"]+)(?:\s+|$))+$/.test(m[3])) return null;
    for (let y of m[3].match(/"[^"]*"|[^\s"]+/g)) {
      y = y.replace(/"/g, '');
      if (!(WIN ? /^[\p{L}\p{N} ._\-+@\\/:]+$/u : /^[\p{L}\p{N} ._\-+@/:]+$/u).test(y) || /^[-/]/.test(WIN ? y : y.replace(/^\//, '')) || y.trim() !== y || (WIN && /:/.test(y.replace(/^[a-z]:[\\/]/i, '')))) return null;
      let g;
      try {
        const tam = P.resolve(kok, y);
        if (fs.lstatSync(tam).isSymbolicLink()) return null;
        g = P.relative(gercek, fs.realpathSync.native(tam));
        // Yol üzerindeki bağ (junction, symlink) başka yeri gösterebilir.
        if (!g || g.startsWith('..') || P.isAbsolute(g) || P.relative(gercek, P.resolve(gercek, P.relative(kok, tam))).toLowerCase() !== g.toLowerCase()) return null;
      } catch { return null; }
      if (g.split(P.sep).some((x) => x.toLowerCase() === '.git')) return null;
      yollar.push(g);
    }
  }
  return yollar.length ? yollar : null;
}

/** Skill klasörlerine giden yollar; tırnaklı yol tırnağa, tırnaksız yol boşluğa kadar sürer. */
function skillYollari(klasorler, WIN) {
  const kacis = (x) => x.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');
  const l = klasorler.map((k) => k.split(/[\\/]/).map(kacis).join('[\\\\/]')).join('|');
  return l ? new RegExp(`"(?:${l})(?:[\\\\/][^"<>|&;\`$%]*)?"|(?:${l})(?:[\\\\/][^\\s"'<>|&;\`$%]*)?(?=[\\s&|;]|$)`, WIN ? 'gi' : 'g') : null;
}
const OKUR = /^\s*(type|dir|more|findstr|cat|ls|head|tail|grep|wc)(\.exe)?\s/i;

/** Komut skill klasörüne dokunuyor mu: '' dokunmuyor, 'okuma' yalnızca okuyor, 'baska' çalıştırıyor veya yazıyor. */
function skillKomutu(komut, klasorler, WIN = process.platform === 'win32') {
  const re = skillYollari(klasorler, WIN), k = String(komut);
  if (!re || !k.match(re)) return '';
  const parca = k.replace(/2>\s*(nul|\/dev\/null|&1)(?=\s|$|[&|;])/gi, ' ').match(/(?:"[^"]*"|'[^']*'|[^"'&|;\r\n])+/g) || [];
  return parca.every((p) => !p.match(re) || (OKUR.test(p) && !/[<>`$%^]/.test(p))) ? 'okuma' : 'baska';
}
/** Okuma komutundan skill yollarını çıkarır; kalanı her zamanki risk denetiminden geçer. */
skillKomutu.sade = (komut, klasorler, WIN = process.platform === 'win32') => String(komut).replace(skillYollari(klasorler, WIN), (y) => (y.includes('..') ? y : ' '));

/** Dosya aracıyla değiştirilince başka programların kendiliğinden çalıştırdığı yerler. */
const hassasYol = (goreli) => /(^|[\\/])(\.git|\.vscode|\.husky|\.github)([\\/]|$)/i.test(goreli);

function* gez(kok, d = kok) {
  let l; try { l = fs.readdirSync(d, { withFileTypes: true }); } catch { return; }
  for (const e of l) {
    if (ATLA.has(e.name)) continue;
    const y = path.join(d, e.name);
    if (e.isDirectory()) yield* gez(kok, y);
    else if (e.isFile()) yield path.relative(kok, y);
  }
}
const iz = (y) => { try { const s = fs.statSync(y); return `${s.size}:${s.mtimeMs}`; } catch { return ''; } };
const ozet = (y) => crypto.createHash('sha256').update(fs.readFileSync(y)).digest('hex');

/** Yedeği alınmadan silinebilen, araçların yeniden ürettiği klasörler. */
const YENIDEN = new Set(['node_modules', '__pycache__', '.pytest_cache', '.next']);

/** Tur başında klasörün kopyası; tur sonunda neyin değiştiği ve geri alma. */
class Yedek {
  constructor(depo, kok) {
    this.kok = kok; this.ust = path.join(depo, 'turbo'); this.id = `${Date.now()}-${crypto.randomBytes(4).toString('hex')}`; this.d = path.join(this.ust, this.id);
    this.once = new Map(); this.eksik = [];
  }

  /** Klasör çok büyükse veya ev klasörüyse yedek alınamaz ve hata verir. */
  al() {
    if ([os.homedir(), path.parse(this.kok).root].some((x) => path.resolve(x) === path.resolve(this.kok))) throw new Error('Turbo, ev klasöründe veya diskin kökünde çalışmaz. Bir proje klasörü açın.');
    const l = []; let toplam = 0;
    for (const g of gez(this.kok)) {
      const s = fs.statSync(path.join(this.kok, g));
      if (l.length >= ADET) throw new Error(`Bu klasörde ${ADET} dosyadan fazlası var, geri alma yedeği alınamadı. Turbo için daha dar bir klasör açın.`);
      if (s.size > TEK || toplam + s.size > TOPLAM) { this.eksik.push(g); this.once.set(g, { iz: `${s.size}:${s.mtimeMs}` }); continue; }
      toplam += s.size; l.push([g, `${s.size}:${s.mtimeMs}`]);
    }
    fs.mkdirSync(this.d, { recursive: true });
    for (const [g, i] of l) {
      const h = path.join(this.d, 'dosya', g);
      fs.mkdirSync(path.dirname(h), { recursive: true }); fs.copyFileSync(path.join(this.kok, g), h);
      this.once.set(g, { iz: i, var: true });
    }
    for (const e of fs.readdirSync(this.ust).sort().slice(0, -SAKLA)) fs.rmSync(path.join(this.ust, e), { recursive: true, force: true });
    return this;
  }

  /** Silinecek yolların bütün dosyalarını yedeğe katar. Biri bile yedeklenemiyorsa false döner ve silme sorulur. */
  kapsa(yollar) {
    const l = [];
    const bak = (g) => {
      const y = path.join(this.kok, g), s = fs.lstatSync(y);
      if (s.isDirectory()) return YENIDEN.has(path.basename(g)) || path.basename(g) !== '.git' && fs.readdirSync(y).every((x) => bak(path.join(g, x)));
      if (!s.isFile() || s.size > TEK || (this.once.has(g) && !this.once.get(g).var)) return false;
      if (!this.once.has(g)) l.push([g, s]);
      return l.length <= ADET;
    };
    try {
      if (!yollar.every(bak) || l.reduce((t, [, s]) => t + s.size, 0) > TOPLAM) return false;
      for (const [g, s] of l) {
        const h = path.join(this.d, 'dosya', g);
        fs.mkdirSync(path.dirname(h), { recursive: true }); fs.copyFileSync(path.join(this.kok, g), h);
        this.once.set(g, { iz: `${s.size}:${s.mtimeMs}`, var: true });
      }
      return true;
    } catch { return false; }
  }

  /** @returns {{yol:string, durum:'yeni'|'degisti'|'silindi', geri:boolean}[]} */
  farklar() {
    const out = [], simdi = new Set(gez(this.kok));
    for (const g of simdi) {
      const o = this.once.get(g), y = path.join(this.kok, g);
      if (!o) out.push({ yol: g, durum: 'yeni', geri: true });
      else if (iz(y) !== o.iz && !(o.var && ozet(y) === ozet(path.join(this.d, 'dosya', g)))) out.push({ yol: g, durum: 'degisti', geri: !!o.var });
    }
    for (const [g, o] of this.once) if (!simdi.has(g)) out.push({ yol: g, durum: 'silindi', geri: !!o.var });
    fs.writeFileSync(path.join(this.d, 'liste.json'), JSON.stringify({ kok: this.kok, l: out.map((x) => ({ ...x, son: iz(path.join(this.kok, x.yol)) })) }));
    return out;
  }

  birak() { fs.rmSync(this.d, { recursive: true, force: true }); }
}

/** Turdaki değişiklikleri geri alır; sonradan yeniden değişen dosyaya dokunmaz. */
function geriAl(depo, id) {
  if (!/^\d+-[0-9a-f]{8}$/.test(id)) throw new Error('Geçersiz yedek.');
  const d = path.join(depo, 'turbo', id), f = path.join(d, 'liste.json');
  if (!fs.existsSync(f)) throw new Error('Bu turun yedeği artık yok. Son on turun yedeği saklanır.');
  const { kok, l } = JSON.parse(fs.readFileSync(f, 'utf8')), alinan = [], kalan = [];
  for (const x of l) {
    const y = path.join(kok, x.yol);
    if (!x.geri || iz(y) !== x.son) { kalan.push(x.yol); continue; }
    if (x.durum === 'yeni') fs.rmSync(y); else { fs.mkdirSync(path.dirname(y), { recursive: true }); fs.copyFileSync(path.join(d, 'dosya', x.yol), y); }
    alinan.push(x.yol);
  }
  fs.rmSync(d, { recursive: true, force: true });
  return { alinan, kalan };
}

module.exports = { riskliKomut, silinenler, komutIzni, skillKomutu, serbestArac, hassasYol, Yedek, geriAl };
