'use strict';
// Güncelleme kaynağındaki katalog.json: uygulama sürümü (ve paketler). Kaynak yoksa uygulama sessizce devam eder.
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawn } = require('child_process');
const { calistir } = require('./python');
const { yeniMi } = require('./skill');

/** Kullanıcı başka kaynak yazmadıysa uygulama güncellemesinin arandığı depo (sahip/depo). Boşsa güncelleme aranmaz. */
const VARSAYILAN_KAYNAK = 'purkusur-pixel/NogAi';
/** Her platformun kurulum dosyası; Releases sayfasındaki dosya adından tanınır. */
const DOSYA = {
  'win32-x64': (s) => `NogAiStudio-Kurulum-${s}.exe`, 'linux-x64': (s) => `NogAiStudio-${s}-linux-x64.deb`, 'linux-arm64': (s) => `NogAiStudio-${s}-linux-arm64.deb`,
  'darwin-arm64': (s) => `NogAiStudio-${s}-mac-arm64.dmg`, 'darwin-x64': (s) => `NogAiStudio-${s}-mac-x64.dmg`,
};
/** Yalnızca değişen dosyaları taşıyan Windows paketi: NogAiStudio-Guncelleme-<en eski sürüm>-<yeni sürüm>.exe */
const KUCUK = /^NogAiStudio-Guncelleme-(\d+\.\d+\.\d+)-(\d+\.\d+\.\d+)\.exe$/;
/** Tüm platformlarda yalnızca değişen eklenti/uygulama dosyalarını güncelleyen artımlı paket: NogAiStudio-Fark-<surum>.zip */
const FARK = /^NogAiStudio-Fark-(\d+\.\d+\.\d+)\.zip$/;
const ozetOku = (f) => /^sha256:([0-9a-f]{64})$/i.exec(f?.digest || '')?.[1] || '';
/** Küçük paket kurulu dosyalara uymazsa kurulum bu dosyaya sürümünü yazar; o sürüm tam paketle kurulur. Sonraki sürümde yine küçük paket denenir. */
const tamGerek = (surum) => { try { return fs.readFileSync(path.join(process.env.LOCALAPPDATA || '-', 'EvrenStudio', 'tam-kurulum'), 'utf16le').replace('\uFEFF', '').split(/\r?\n/)[0] === surum; } catch { return false; } };
const dosyaSha = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');


class Site {
  /** @param uygulamaKoku vscode.env.appRoot; Mac'te değişecek .app buradan bulunur. eklentiKoku: artımlı güncellemede yalnızca değişen dosyaların yazılacağı klasör. */
  constructor({ ayarlar, surum, platform = `${process.platform}-${process.arch}`, uygulamaKoku = '', eklentiKoku = '', depolar = null }) { Object.assign(this, { ayarlar, surum, platform, uygulamaKoku, eklentiKoku, depolar }); this.uygulama = null; this.baskaPlatform = ''; this.yenilik = { yeni: [], guncelle: [] }; }

  /** Kaynak: GitHub deposu (kullanici/depo veya adresi) ya da https sitesi. Boşsa null. */
  kaynak() {
    const s = String(this.ayarlar.v.site || VARSAYILAN_KAYNAK).trim().replace(/\/+$/, '').replace(/\.git$/, '');
    if (!s) return null;
    const g = /^(?:https:\/\/github\.com\/)?([\w-]+\/[\w.-]+)$/.exec(s);
    if (g) return { depo: g[1], kok: new URL(`https://raw.githubusercontent.com/${g[1]}/HEAD/`) };
    const kok = new URL(s + '/');
    if (kok.protocol !== 'https:' && !['localhost', '127.0.0.1'].includes(kok.hostname)) throw new Error('Site adresi https:// ile başlamalı.');
    return { kok };
  }

  /** Dosya adresi kaynağın kendisinde (GitHub'da o deponun içinde) olmalı; başka yeri gösteren katalog kabul edilmez. */
  adres(goreli) {
    const k = this.kaynak();
    if (!k) throw new Error('Güncelleme kaynağı ayarlanmadı.');
    const u = new URL(String(goreli), k.kok), icinde = u.origin === k.kok.origin && u.pathname.startsWith(k.kok.pathname);
    if (!icinde && !(k.depo && u.href.toLowerCase().startsWith(`https://github.com/${k.depo}/releases/download/`.toLowerCase())) && !(k.depo && u.href.toLowerCase().startsWith(`https://api.github.com/repos/${k.depo}/releases/assets/`.toLowerCase()))) throw new Error('Katalogdaki dosya adresi başka bir yeri gösteriyor.');
    return u.href;
  }

  sonucGuvenli(adres) { const k = this.kaynak(), u = new URL(adres); return u.origin === k.kok.origin || (!!k.depo && u.protocol === 'https:' && /(^|\.)(github\.com|githubusercontent\.com)$/.test(u.hostname)); }

  /** Önce anahtarsız istenir; yalnız özel depoda ve yalnız GitHub'ın kendi API'sine bağlı hesabın anahtarı gönderilir. */
  async getir(adres, oz = {}) {
    const y = await fetch(adres, oz), u = new URL(adres);
    if (![401, 403, 404].includes(y.status) || u.hostname !== 'api.github.com' || !this.depolar) return y;
    const h = this.depolar.v.hesaplar.find((x) => x.tur === 'github' && x.adres === 'https://github.com'), a = h && await this.depolar.anahtar(h.id);
    return a ? fetch(adres, { ...oz, headers: { ...oz.headers, Authorization: `Bearer ${a}` } }) : y;
  }

  /** GitHub deposunun son sürümü (Releases). Dosyanın özetini GitHub hesaplar; bu platformun dosyası yoksa dosya boş gelir. */
  async sonSurum() {
    try {
      const k = this.kaynak();
      if (!k?.depo) return null;
      const y = await this.getir(`https://api.github.com/repos/${k.depo}/releases/latest`, { signal: AbortSignal.timeout(15000), cache: 'no-store', headers: { Accept: 'application/vnd.github+json' } });
      if (!y.ok) return null;
      const j = await y.json(), surum = /^v?(\d+\.\d+\.\d+)$/.exec(j.tag_name || '')?.[1];
      if (!surum) return null;
      const f = (j.assets || []).find((x) => x.name === DOSYA[this.platform]?.(surum) && x.state === 'uploaded'), sha256 = ozetOku(f);
      const kucuk = this.platform !== 'win32-x64' ? [] : (j.assets || []).map((x) => ({ x, m: KUCUK.exec(x.name) })).filter(({ x, m }) => m && m[2] === surum && x.state === 'uploaded' && ozetOku(x)).map(({ x, m }) => ({ taban: m[1], dosya: x.url, sha256: ozetOku(x) }));
      const farkAsset = (j.assets || []).find((x) => { const m = FARK.exec(x.name); return m && m[1] === surum && x.state === 'uploaded' && ozetOku(x); });
      const fark = farkAsset ? { dosya: farkAsset.url, sha256: ozetOku(farkAsset) } : null;
      return { surum, dosya: sha256 ? f.url : '', sha256, kucuk, fark, notlar: String(j.body || '') };
    } catch { return null; }
  }

  /** Katalogdaki uygulama kaydı: dosyalar[platform], eski biçimde yalnızca Windows. */
  kataloktan(u) {
    if (!u?.surum) return null;
    const p = u.dosyalar?.[this.platform] || (this.platform.startsWith('win32') ? u : null), iyi = p?.dosya && /^[0-9a-f]{64}$/i.test(p.sha256 || '');
    const f = u.fark && u.fark.dosya && /^[0-9a-f]{64}$/i.test(u.fark.sha256 || '') ? { dosya: String(u.fark.dosya), sha256: u.fark.sha256.toLowerCase() } : null;
    return { surum: String(u.surum).slice(0, 20), dosya: iyi ? String(p.dosya) : '', sha256: iyi ? p.sha256 : '', fark: f, notlar: String(u.notlar || '') };
  }

  /** Katalog yoksa null döner. */
  async katalog() {
    try {
      const y = await fetch(this.adres('katalog.json'), { signal: AbortSignal.timeout(15000), cache: 'no-store' });
      if (!y.ok) return null;
      const j = await y.json();
      return j && typeof j === 'object' && !Array.isArray(j) ? j : null;
    } catch { return null; }
  }

  /** Kaynak uygulamanın kendi deposu mu? Hazır skill'ler yalnızca oradan güncellenir; başka kaynaktaki aynı adlı paket hazır skill'in yetkilerini alamaz. */
  resmi() { return this.kaynak()?.depo?.toLowerCase() === VARSAYILAN_KAYNAK.toLowerCase(); }

  /** Açılıştaki bakış: kurulabilecek yeni skill'ler ve güncellemeler. Bağlantı yoksa boş gelir. */
  async skillYenilik(skiller) {
    const l = await this.paketler(skiller).catch(() => null) || [];
    this.yenilik = { yeni: l.filter((p) => p.durum === 'yeni'), guncelle: l.filter((p) => p.durum === 'guncelle') };
    return this.yenilik;
  }

  /** Katalogdaki paketler, kurulu olanlarla karşılaştırılmış: durum = yeni | kurulu | guncelle | hazir. Kaynak yoksa null. */
  async paketler(skiller) {
    if (!this.kaynak()) return null;
    const k = await this.katalog();
    if (!k) throw new Error('Paket listesi alınamadı. Kaynakta katalog.json yok veya bağlantı kurulamadı.');
    const y = (x, n) => String(x ?? '').slice(0, n);
    return (Array.isArray(k.paketler) ? k.paketler : []).slice(0, 1000).filter((p) => /^[a-z0-9][a-z0-9-]{0,47}$/.test(p?.id || '') && p.dosya && /^[0-9a-f]{64}$/i.test(p.sha256 || '')).map((p) => {
      const s = skiller.find((x) => x.id === p.id), surum = y(p.surum, 20) || '1.0.0';
      return { id: p.id, baslik: y(p.baslik, 80) || p.id, aciklama: y(p.aciklama, 400), yazar: y(p.yazar, 80), surum, yenilik: y(p.yenilik, 200), simge: /^[a-z-]+$/.test(p.simge || '') ? p.simge : 'extensions', dosya: String(p.dosya), sha256: p.sha256.toLowerCase(),
        kurulu: s?.surum || '', durum: !s ? 'yeni' : s.hazir && !this.resmi() ? 'hazir' : yeniMi(surum, s.surum || '0') ? 'guncelle' : s.hazir ? 'hazir' : 'kurulu' };
    });
  }

  /** GitHub'da paket önerme sayfası: yazma yetkisi olmayan kişi için GitHub çatal ve birleştirme isteği açar. */
  onermeAdresi() { const k = this.kaynak(); return k?.depo ? `https://github.com/${k.depo}/upload/main/paketler` : ''; }

  /** @returns {'yok'|'guncel'|'var'|'dosyayok'} dosyayok: yeni sürüm var ama bu işletim sistemi için dosyası yok */
  async denetle() {
    const [k, r] = await Promise.all([this.katalog(), this.sonSurum()]), l = [this.kataloktan(k?.uygulama), r].filter(Boolean);
    this.uygulama = null; this.baskaPlatform = '';
    const u = l.filter((x) => x.dosya || x.fark).reduce((a, b) => (!a || yeniMi(b.surum, a.surum) ? b : a), null);
    if (u && yeniMi(u.surum, this.surum)) {
      const kucuk = l.flatMap((x) => (x.surum === u.surum && x.kucuk) || []).find((x) => !yeniMi(x.taban, this.surum));
      const fark = l.find((x) => x.surum === u.surum && x.fark)?.fark || u.fark || null;
      this.uygulama = { ...u, kucuk, fark, sha256: (u.sha256 || '').toLowerCase(), notlar: u.notlar.slice(0, 2000) }; return 'var';
    }
    this.baskaPlatform = l.find((x) => !x.dosya && !x.fark && yeniMi(x.surum, this.surum))?.surum || '';
    return this.baskaPlatform ? 'dosyayok' : u ? 'guncel' : 'yok';
  }

  /** Dosyayı indirir; özeti katalogdakiyle aynı değilse siler ve hata verir. */
  async indir(goreli, sha256, ad, ilerleme, sinyal) {
    const y = await this.getir(this.adres(goreli), { signal: sinyal, headers: { Accept: 'application/octet-stream' } });
    if (!y.ok || !this.sonucGuvenli(y.url)) throw new Error(`İndirilemedi (${y.status}).`);
    const boy = Number(y.headers.get('content-length')) || 0, d = fs.mkdtempSync(path.join(os.tmpdir(), 'evren-indirme-')), f = path.join(d, ad), ozet = crypto.createHash('sha256');
    const dosya = await fs.promises.open(f, 'w');
    let n = 0;
    try { for await (const p of y.body) { n += p.length; if (n > 1.5e9) throw new Error('Dosya beklenenden büyük.'); ozet.update(p); await dosya.write(p); ilerleme?.(n, boy); } } catch (e) { await dosya.close(); fs.rmSync(d, { recursive: true, force: true }); throw e; }
    await dosya.close();
    if (ozet.digest('hex') !== String(sha256).toLowerCase()) { fs.rmSync(d, { recursive: true, force: true }); throw new Error('İndirilen dosya katalogdaki özetle uyuşmuyor. Dosya silindi, hiçbir şey kurulmadı.'); }
    return f;
  }

  /**
   * Dosya bazlı artımlı güncelleme: tüm projeyi/kurulumu silmeden yalnızca SHA-256 özeti değişen veya yeni eklenen dosyaları yazar.
   * Yazma izni yoksa veya fark paketi yoksa null döner (tam/küçük kurulum yedeğine geçilir).
   */
  async artimliGuncelle(ilerleme, sinyal) {
    const f = this.uygulama?.fark;
    if (!f || !this.eklentiKoku) return null;
    try { fs.accessSync(this.eklentiKoku, fs.constants.W_OK); } catch { return null; }
    const zipYol = await this.indir(f.dosya, f.sha256, `NogAiStudio-Fark-${this.uygulama.surum.replace(/[^\w.-]/g, '')}.zip`, ilerleme, sinyal);
    const gecici = path.dirname(zipYol), acilan = path.join(gecici, 'acilan'), yedek = path.join(gecici, 'yedek');
    fs.mkdirSync(acilan, { recursive: true }); fs.mkdirSync(yedek, { recursive: true });
    const yazilan = [], eklenen = [];
    try {
      const r = this.platform.startsWith('win32')
        ? await calistir('powershell.exe', ['-NoLogo', '-NoProfile', '-Command', `Expand-Archive -LiteralPath '${zipYol.replace(/'/g, "''")}' -DestinationPath '${acilan.replace(/'/g, "''")}' -Force`])
        : await calistir('unzip', ['-oq', zipYol, '-d', acilan]);
      if (r.kod !== 0) throw new Error('Artımlı güncelleme paketi açılamadı.');
      const manifest = JSON.parse(fs.readFileSync(path.join(acilan, 'manifest.json'), 'utf8'));
      const dosyalar = manifest.dosyalar || {}, silinen = Array.isArray(manifest.silinen) ? manifest.silinen : [];
      const kok = path.resolve(this.eklentiKoku);
      const guvenli = (goreli) => {
        const g = String(goreli || '').replace(/\\/g, '/').replace(/^\/+/, '');
        if (!g || g.includes('..') || path.isAbsolute(g)) throw new Error(`Geçersiz dosya yolu: ${goreli}`);
        const hedef = path.resolve(kok, g);
        if (!hedef.startsWith(kok + path.sep)) throw new Error(`Klasör dışına yazma engellendi: ${goreli}`);
        return { g, hedef };
      };
      let degisen = 0, atlanan = 0, silinenSay = 0;
      for (const [goreli, beklenenSha] of Object.entries(dosyalar)) {
        const { g, hedef } = guvenli(goreli);
        const kaynak = path.join(acilan, 'dosyalar', ...g.split('/'));
        if (!fs.existsSync(kaynak)) throw new Error(`Pakette eksik dosya: ${g}`);
        if (dosyaSha(kaynak) !== String(beklenenSha).toLowerCase()) throw new Error(`Dosya özeti uyuşmuyor: ${g}`);
        if (fs.existsSync(hedef) && dosyaSha(hedef) === String(beklenenSha).toLowerCase()) { atlanan++; continue; }
        fs.mkdirSync(path.dirname(hedef), { recursive: true });
        if (fs.existsSync(hedef)) {
          const ydk = path.join(yedek, ...g.split('/'));
          fs.mkdirSync(path.dirname(ydk), { recursive: true });
          fs.copyFileSync(hedef, ydk);
          yazilan.push([hedef, ydk]);
        } else {
          eklenen.push(hedef);
        }
        fs.copyFileSync(kaynak, hedef);
        degisen++;
      }
      for (const goreli of silinen) {
        const { hedef } = guvenli(goreli);
        if (fs.existsSync(hedef)) { fs.rmSync(hedef, { force: true }); silinenSay++; }
      }
      return { artimli: true, degisen, atlanan, silinen: silinenSay };
    } catch (e) {
      // Yarıda kalırsa değiştirilen dosyaları geri al
      for (const [hedef, ydk] of yazilan) try { fs.copyFileSync(ydk, hedef); } catch { /* yoksay */ }
      for (const hedef of eklenen) try { fs.rmSync(hedef, { force: true }); } catch { /* yoksay */ }
      throw e;
    } finally {
      fs.rmSync(gecici, { recursive: true, force: true });
    }
  }

  async guncellemeIndir(ilerleme, sinyal) {
    if (!this.uygulama) throw new Error('Yeni sürüm yok.');
    const ad = DOSYA[this.platform];
    if (!ad) throw new Error('Bu işletim sistemi için otomatik güncelleme yok.');
    if (this.platform.startsWith('darwin')) this.macUygulama();      // değiştirilemeyecekse boşuna indirilmesin
    const k = this.uygulama.kucuk;
    if (k && !tamGerek(this.uygulama.surum)) try { return await this.indir(k.dosya, k.sha256, 'NogAiStudio-Guncelleme.exe', ilerleme, sinyal); } catch (e) { if (sinyal?.aborted) throw e; /* tam paket iner */ }
    return this.indir(this.uygulama.dosya, this.uygulama.sha256, ad(this.uygulama.surum.replace(/[^\w.-]/g, '')), ilerleme, sinyal);
  }

  /** Çalışan "NogAi Studio.app" klasörü; yerinde değiştirilemiyorsa nedenini söyler. */
  macUygulama() {
    const app = path.resolve(this.uygulamaKoku, '..', '..', '..');
    if (!app.endsWith('.app')) throw new Error('Uygulamanın yeri bulunamadı. Yeni sürümü Releases sayfasından elle indirin.');
    const tasi = "NogAi Studio'yu Uygulamalar (Applications) klasörüne taşıyıp oradan açın, sonra yeniden güncelleyin.";
    if (app.includes('/AppTranslocation/') || app.startsWith('/Volumes/')) throw new Error(tasi);
    try { fs.accessSync(path.dirname(app), fs.constants.W_OK); fs.accessSync(app, fs.constants.W_OK); } catch { throw new Error(`Uygulama klasörüne yazılamıyor. ${tasi}`); }
    return app;
  }

  /**
   * Kurulumu başlatır; ardından uygulama kapatılır. Linux'ta paket kurulana kadar bekler.
   * @param pid uygulamanın ana işlemi: Linux ve Mac'te kapanması beklenip yeni sürüm açılır.
   */
  async kur(f, pid = Number(process.env.VSCODE_PID) || 0) {
    const env = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^(ELECTRON_|VSCODE_)/.test(k)));
    const arkada = (k, a) => new Promise((coz, at) => { const c = spawn(k, a, { detached: true, stdio: 'ignore', env, cwd: os.tmpdir() }); c.once('error', at); c.once('spawn', () => { c.unref(); coz(); }); });
    const bekle = 'i=0; while [ "$1" -gt 0 ] && kill -0 "$1" 2>/dev/null && [ $i -lt 120 ]; do sleep 0.5; i=$((i+1)); done; ';
    if (this.platform.startsWith('win32')) return arkada(f, ['/GUNCELLE']);      // karşılama sayfaları atlanır, uygulamanın kapanması beklenir, bitince yeniden açılır
    if (this.platform.startsWith('linux')) {
      // Paketi _apt kullanıcısı da okuyabilmeli.
      fs.chmodSync(path.dirname(f), 0o755); fs.chmodSync(f, 0o644);
      const r = await calistir('pkexec', ['apt-get', 'install', '-y', f], { env: { DEBIAN_FRONTEND: 'noninteractive' } });
      if (r.kod !== 0) throw new Error(`${[126, 127].includes(r.kod) ? 'Kurulum için yönetici izni verilmedi.' : 'Paket kurulamadı.'} Terminalde şu komutla kurabilirsiniz:\nsudo apt install ${f}`);
      return arkada('sh', ['-c', `${bekle}exec nogai-studio`, 'sh', String(pid)]);
    }
    const app = this.macUygulama(), d = path.dirname(f), bag = path.join(d, 'bag'), yeni = path.join(d, 'yeni.app');
    fs.mkdirSync(bag, { recursive: true });
    let r = await calistir('hdiutil', ['attach', '-nobrowse', '-readonly', '-noautoopen', '-mountpoint', bag, f]);
    if (r.kod !== 0) throw new Error(`İndirilen disk görüntüsü açılamadı. ${r.err.trim().slice(-300)}`);
    try {
      const ad = fs.readdirSync(bag).find((x) => x.endsWith('.app') && fs.existsSync(path.join(bag, x, 'Contents', 'Info.plist')));
      if (!ad) throw new Error('İndirilen disk görüntüsünde uygulama yok.');
      r = await calistir('ditto', [path.join(bag, ad), yeni]);
      if (r.kod !== 0) throw new Error(`İndirilen uygulama kopyalanamadı. ${r.err.trim().slice(-300)}`);
    } finally { if ((await calistir('hdiutil', ['detach', bag])).kod !== 0) await calistir('hdiutil', ['detach', '-force', bag]); }
    // Eski uygulama, yenisi yerine tam kopyalanana kadar yanında durur; kopyalama yarıda kalırsa geri konur.
    return arkada('sh', ['-c', `${bekle}rm -rf "$2.eski"; mv "$2" "$2.eski" && { if ditto "$3" "$2"; then rm -rf "$2.eski" "$4"; else rm -rf "$2"; mv "$2.eski" "$2"; fi; }; open "$2"`, 'sh', String(pid), app, yeni, d]);
  }
}
module.exports = { Site, yeniMi, VARSAYILAN_KAYNAK };
