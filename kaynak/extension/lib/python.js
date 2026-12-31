'use strict';
// Python bulma, yardımcı betikleri çalıştırma ve süreç ağacını durdurma.
const { spawn, spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const BETIKLER = path.join(__dirname, '..', 'python');
const WIN = process.platform === 'win32';

function durdur(p) {
  if (!p.pid || p.exitCode !== null) return;
  if (WIN) spawn('taskkill', ['/PID', String(p.pid), '/T', '/F'], { windowsHide: true });
  else { try { process.kill(-p.pid, 'SIGKILL'); } catch { p.kill('SIGKILL'); } }
}

/** Komutu çalıştırır; çıktıyı canlı aktarır. Hiçbir zaman reddetmez, sonuç nesnesi döner. */
function calistir(komut, argv, { girdi, cwd, env, sure = 600000, sinyal, cikti, kabuk = false, tavan = 4e6 } = {}) {
  return new Promise((coz) => {
    let out = '', err = '', bitti = false, neden = '';
    const p = spawn(komut, argv, {
      cwd, windowsHide: true, detached: !WIN, shell: kabuk,
      env: { ...process.env, ELECTRON_RUN_AS_NODE: undefined, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8', ...env },
    });
    const kes = (n) => { neden = n; durdur(p); };
    const saat = setTimeout(() => kes('sure'), sure);
    const iptal = () => kes('iptal');
    sinyal?.addEventListener('abort', iptal, { once: true });
    if (sinyal?.aborted) iptal();
    const son = (kod, hata) => {
      if (bitti) return;
      bitti = true;
      clearTimeout(saat);
      sinyal?.removeEventListener('abort', iptal);
      coz({ kod, out, err: hata ? String(hata.message) : err, neden });
    };
    p.stdout.setEncoding('utf8'); p.stderr.setEncoding('utf8');
    p.stdout.on('data', (d) => { if (out.length < tavan) out += d; cikti?.(d, 'out'); });
    p.stderr.on('data', (d) => { err = (err + d).slice(-60000); cikti?.(d, 'err'); });
    p.on('error', (e) => son(-1, e));
    p.on('close', (k) => son(k));
    p.stdin.on('error', () => {});
    p.stdin.end(girdi ?? '');
  });
}

/** Masaüstünden açılan uygulamanın PATH'i kısadır; Homebrew ve kullanıcı klasörlerindeki programlar da bulunsun. */
function yollariEkle(env = process.env, ev = require('os').homedir()) {
  if (WIN) return;
  const var_ = (env.PATH || '/usr/bin:/bin').split(':');
  const ek = ['/opt/homebrew/bin', '/usr/local/bin', path.join(ev, '.local/bin'), path.join(ev, '.npm-global/bin'), '/usr/local/share/dotnet', path.join(ev, '.dotnet')];
  env.PATH = [...var_, ...ek.filter((k) => !var_.includes(k) && fs.existsSync(k))].join(':');
}

const onarilamaz = new Set();
/**
 * Sanal ortam (venv), kurulduğu Python'un tam yolunu saklar; uygulama başka klasöre kurulunca açılmaz. Ortamı şimdiki Python'a bağlar,
 * içindeki paketler yerinde kalır. Kullanılabilir bir ortam varsa true döner; false ise ortam yeniden kurulmalıdır.
 */
function ortamOnar(ortam, python) {
  const py = path.join(ortam, WIN ? 'Scripts/python.exe' : 'bin/python'), cfg = path.join(ortam, 'pyvenv.cfg');
  let metin;
  // Mac ve Linux'ta python bir bağdır; hedefi yoksa existsSync false döner.
  try { metin = fs.readFileSync(cfg, 'utf8'); } catch { return fs.existsSync(py); }
  const al = (ad) => (new RegExp(`^${ad}[ \\t]*=[ \\t]*(.*?)[ \\t\\r]*$`, 'mi').exec(metin) || [])[1] || '';
  if (WIN ? !fs.existsSync(py) : !fs.lstatSync(py, { throwIfNoEntry: false })) return false;
  if (WIN ? fs.existsSync(path.join(al('home'), 'python.exe')) : fs.existsSync(py)) return true;
  if (onarilamaz.has(ortam + python)) return false;
  try {
    const r = spawnSync(python, ['-I', '-c', "import sys;print(getattr(sys,'_base_executable','') or sys.executable);print('%d.%d'%sys.version_info[:2])"], { encoding: 'utf8', timeout: 20000, windowsHide: true, env: { ...process.env, ELECTRON_RUN_AS_NODE: undefined, PYTHONUTF8: '1' } });
    const [yeni, surum] = r.status === 0 ? r.stdout.trim().split(/\r?\n/) : [];
    // Paketler Python sürümüne özeldir; sürüm değiştiyse yol düzeltmek yetmez.
    if (!surum || !`${al('version') || al('version_info')}.`.startsWith(`${surum}.`)) throw new Error('sürüm farklı');
    const yaz = (ad, d) => { metin = metin.replace(new RegExp(`^${ad}[ \\t]*=.*$`, 'mi'), () => `${ad} = ${d}`); };
    yaz('home', path.dirname(yeni)); yaz('executable', yeni);
    if (!WIN) for (const ad of ['python', 'python3', `python${surum}`]) {
      const b = path.join(ortam, 'bin', ad);
      if (fs.lstatSync(b, { throwIfNoEntry: false })?.isSymbolicLink() && !fs.existsSync(b)) { fs.unlinkSync(b); fs.symlinkSync(yeni, b); }
    }
    fs.writeFileSync(cfg + '.yeni', metin); fs.renameSync(cfg + '.yeni', cfg);
    return true;
  } catch { onarilamaz.add(ortam + python); return false; }
}

class Python {
  constructor(ayarlar, uygulamaKoku) { this.ayarlar = ayarlar; this.kok = uygulamaKoku; }

  /** Öncelik: ayardaki yol, uygulamayla gelen Python, sistemdeki Python. */
  yol() {
    const adaylar = [this.ayarlar.v.python, process.env.EVREN_PYTHON,
      path.join(this.kok, 'python', 'python.exe'), path.join(this.kok, 'python', 'bin', 'python3')];
    return adaylar.find((p) => p && fs.existsSync(p)) || (WIN ? 'python' : 'python3');
  }

  /** JSON alıp JSON döndüren yardımcı betik. Hata olursa Error fırlatır. */
  async betik(ad, istek, ayar = {}) {
    const r = await calistir(ayar.python || this.yol(), ['-I', '-B', '-X', 'utf8', path.join(BETIKLER, ad)],
      { girdi: JSON.stringify(istek), ...ayar });
    if (r.neden === 'iptal') throw new Error('Durduruldu.');
    if (r.neden === 'sure') throw new Error('Süre doldu, işlem durduruldu.');
    if (r.kod === 0) { try { return JSON.parse(r.out); } catch { /* aşağıda */ } }
    if (r.kod === -1) throw new Error(`Python başlatılamadı (${this.yol()}): ${r.err}`);
    throw new Error(r.err.trim().split('\n').slice(-3).join('\n') || `Python ${r.kod} koduyla kapandı.`);
  }

  async surum() {
    const r = await calistir(this.yol(), ['-I', '-c', 'import sys;print(sys.version.split()[0])'], { sure: 15000 });
    return r.kod === 0 ? r.out.trim() : '';
  }
}

module.exports = { Python, calistir, durdur, ortamOnar, yollariEkle, WIN };
