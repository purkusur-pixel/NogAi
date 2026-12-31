'use strict';
// Git programı: bilgisayardaki kullanılır, yoksa kullanıcı onayıyla taşınabilir sürümü iner. Anahtar komut satırına veya dosyaya yazılmaz.
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { calistir, WIN } = require('./python');

const MAC = process.platform === 'darwin';
// GitHub Desktop'ın kullandığı taşınabilir Git (GPL-2.0). Özetler dugite 3.3.4 paketinden alındı.
const SURUM = '2.56.1', KAYNAK = 'https://github.com/desktop/dugite-native/releases/download/v2.56.1-1/dugite-native-v2.56.1-43cd244-';
const PAKET = {
  'win32-x64': ['windows-x64', '1f5d4b9bea63233fdf76edd66b5b9555da12e5ca6769fc5bed2937a7d9bd4725'],
  'win32-arm64': ['windows-arm64', '81ca7b488dd09fa1a6d034130ed567f9ab59f3bfbf3006a0f383f43d37641a09'],
  'darwin-x64': ['macOS-x64', '4522e2bdcc52c8f205f5fe561d337a24fa0a16d190ac47eb85fcc09a5fdb9da4'],
  'darwin-arm64': ['macOS-arm64', '50d3cc0c2370304a137f52083912607b458fd05b2e1fed323379a8d264b5582a'],
  'linux-x64': ['ubuntu-x64', 'ec5d29407d0cf0a0cbd00bbd89b79a91a8213c03581893fcc5e3709387c9ca19'],
  'linux-arm64': ['ubuntu-arm64', '6b6ee4dd181bc513d4a5b63be9ddfd11c629c870a6bcd4fa5485ab9348f6e8be'],
};
const EN_AZ = [2, 31];      // GIT_CONFIG_COUNT bu sürümle geldi

class Git {
  /** @param klasor taşınabilir Git'in ineceği yer */
  constructor(klasor) { this.klasor = klasor; this.program = null; }

  /** Taşınabilir Git'in programı ve ortamı. */
  tasinabilir(k = path.join(this.klasor, SURUM)) {
    if (WIN) {
      const alt = process.arch === 'arm64' ? 'clangarm64' : 'ucrt64';
      return { exe: path.join(k, 'cmd', 'git.exe'), yollar: [path.join(k, alt, 'bin'), path.join(k, alt, 'usr', 'bin')], env: { GIT_EXEC_PATH: path.join(k, alt, 'libexec', 'git-core') } };
    }
    return { exe: path.join(k, 'bin', 'git'), yollar: [], env: { GIT_EXEC_PATH: path.join(k, 'libexec', 'git-core'), GIT_CONFIG_SYSTEM: path.join(k, 'etc', 'gitconfig'), GIT_TEMPLATE_DIR: path.join(k, 'share', 'git-core', 'templates'),
      ...(MAC ? {} : { PREFIX: k, ...(process.env.GIT_SSL_CAINFO ? {} : { GIT_SSL_CAINFO: path.join(k, 'ssl', 'cacert.pem') }) }) } };
  }

  /** Tam yol aranır: Windows'ta yalnız ad verilirse önce çalışma klasöründeki git.exe çalışırdı. */
  adaylar() {
    const l = (process.env.PATH || process.env.Path || '').split(path.delimiter).filter((d) => path.isAbsolute(d)).map((d) => path.join(d, WIN ? 'git.exe' : 'git'));
    if (WIN) for (const k of [process.env.ProgramFiles, process.env.LOCALAPPDATA && path.join(process.env.LOCALAPPDATA, 'Programs')]) if (k) l.push(path.join(k, 'Git', 'cmd', 'git.exe'));
    if (MAC) l.push('/opt/homebrew/bin/git', '/usr/local/bin/git');
    return [...new Set(l)].filter((f) => fs.existsSync(f));
  }

  /** Kullanılabilir Git; yoksa null. */
  async bul() {
    if (this.program && fs.existsSync(this.program.exe)) return this.program;
    for (const p of [...this.adaylar().map((exe) => ({ exe, yollar: [], env: {} })), this.tasinabilir()]) {
      if (!fs.existsSync(p.exe)) continue;
      // Mac'teki /usr/bin/git, geliştirici araçları kurulu değilse kurulum penceresi açar.
      if (MAC && p.exe === '/usr/bin/git' && (await calistir('/usr/bin/xcode-select', ['-p'], { sure: 10000 })).kod !== 0) continue;
      const r = await calistir(p.exe, ['--version'], { sure: 15000, env: this.ortam(p) }), m = /(\d+)\.(\d+)/.exec(r.out);
      if (r.kod === 0 && m && (+m[1] > EN_AZ[0] || (+m[1] === EN_AZ[0] && +m[2] >= EN_AZ[1]))) return (this.program = p);
    }
    return null;
  }

  ortam(p) {
    const yol = WIN ? 'Path' : 'PATH', eski = process.env.PATH || process.env.Path || '';
    return { ...p.env, ...(p.yollar.length ? { [yol]: [...p.yollar, eski].join(path.delimiter) } : {}) };
  }

  /** Taşınabilir Git'i indirir, özetini doğrular ve açar. */
  async indir(ilerleme, sinyal) {
    const k = PAKET[`${process.platform}-${process.arch}`];
    if (!k) throw new Error('Bu bilgisayar için hazır Git yok. https://git-scm.com adresinden kurup yeniden deneyin.');
    fs.mkdirSync(this.klasor, { recursive: true });
    const d = fs.mkdtempSync(path.join(this.klasor, 'inen-')), f = path.join(d, 'git.tar.gz'), ac = path.join(d, 'git');
    try {
      const y = await fetch(`${KAYNAK}${k[0]}.tar.gz`, { signal: sinyal });
      if (!y.ok) throw new Error(`Git indirilemedi (${y.status}).`);
      const boy = Number(y.headers.get('content-length')) || 0, ozet = crypto.createHash('sha256'), dosya = await fs.promises.open(f, 'w');
      let n = 0;
      try { for await (const p of y.body) { n += p.length; if (n > 4e8) throw new Error('Dosya beklenenden büyük.'); ozet.update(p); await dosya.write(p); ilerleme?.(n, boy); } } finally { await dosya.close(); }
      if (ozet.digest('hex') !== k[1]) throw new Error('İndirilen Git dosyası doğrulanamadı ve silindi.');
      fs.mkdirSync(ac);
      const tar = WIN ? path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'tar.exe') : 'tar';
      const r = await calistir(tar, ['-xzf', f, '-C', ac], { sinyal });
      if (r.kod !== 0) throw new Error(`Git açılamadı: ${r.err.trim().slice(-300)}`);
      const hedef = path.join(this.klasor, SURUM);
      fs.rmSync(hedef, { recursive: true, force: true }); fs.renameSync(ac, hedef);
    } finally { fs.rmSync(d, { recursive: true, force: true }); }
    this.program = null;
    if (!await this.bul()) throw new Error('İndirilen Git bu bilgisayarda çalışmadı. https://git-scm.com adresinden kurup yeniden deneyin.');
  }

  /**
   * Git komutu. Hata kodunda Error fırlatır (serbest: true ise sonucu döndürür).
   * @param o { cwd, dir, agac, index, girdi, sinyal, sure, serbest, ayar: {anahtar: değer}, kimlik: {adres, kullanici, anahtar}, env }
   */
  async kos(argv, o = {}) {
    const p = await this.bul();
    if (!p) throw new Error('Git bulunamadı.');
    const bos = path.join(this.klasor, 'bos');
    fs.mkdirSync(bos, { recursive: true });
    // Depodaki kancalar ve dosya izleyici çalıştırılmaz; bilgisayarda kayıtlı başka girişler kullanılmaz.
    const ayar = [['core.quotepath', 'false'], ['core.fsmonitor', 'false'], ['core.longpaths', 'true'], ['core.hooksPath', bos], ['credential.helper', ''], ['gc.auto', '0'], ['protocol.ext.allow', 'never'], ['advice.detachedHead', 'false'], ['commit.gpgSign', 'false'], ...Object.entries(o.ayar || {})];
    if (o.cwd) ayar.push(['safe.directory', fs.realpathSync(o.cwd).replace(/\\/g, '/')]);
    if (o.kimlik?.anahtar) ayar.push([`http.${o.kimlik.adres}/.extraHeader`, 'Authorization: Basic ' + Buffer.from(`${o.kimlik.kullanici}:${o.kimlik.anahtar}`).toString('base64')]);
    const env = { ...this.ortam(p), LC_ALL: 'C', LANGUAGE: 'en', GIT_TERMINAL_PROMPT: '0', GCM_INTERACTIVE: 'never', GIT_ASKPASS: '', SSH_ASKPASS: '', GIT_EDITOR: 'true', GIT_CONFIG_PARAMETERS: undefined,
      GIT_DIR: o.dir, GIT_WORK_TREE: o.agac, GIT_INDEX_FILE: o.index, GIT_TRACE: undefined, GIT_TRACE_CURL: undefined, GIT_CURL_VERBOSE: undefined, GIT_CONFIG_COUNT: String(ayar.length), ...o.env };
    ayar.forEach(([k, v], i) => { env[`GIT_CONFIG_KEY_${i}`] = k; env[`GIT_CONFIG_VALUE_${i}`] = String(v); });
    const r = await calistir(p.exe, argv, { cwd: o.cwd || bos, env, girdi: o.girdi, sinyal: o.sinyal, sure: o.sure || 1800000, tavan: 5e7, cikti: o.cikti });
    if (r.neden === 'iptal') throw new Error('Durduruldu.');
    if (r.neden === 'sure') throw new Error('Git işlemi çok uzun sürdü, durduruldu.');
    if (r.kod !== 0 && !o.serbest) throw Object.assign(new Error(r.err.trim() || `Git ${r.kod} koduyla kapandı.`), { git: true });
    return r;
  }

  /** Kullanıcının kendi "yok say" listesi; bizimkiyle birleştirilir. */
  async genelYoksay() {
    const f = (await this.kos(['config', '--global', '--type=path', '--get', 'core.excludesFile'], { serbest: true })).out.trim() || path.join(process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config'), 'git', 'ignore');
    try { return fs.readFileSync(f, 'utf8'); } catch { return ''; }
  }
}

module.exports = { Git, SURUM };
