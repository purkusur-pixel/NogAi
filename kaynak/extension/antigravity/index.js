'use strict';
// Antigravity -> NogAi Studio Bağımsız Stdio MCP Sunucusu (Sıfır harici bağımlılık).
// - NogAi Studio açıkken 127.0.0.1 üzerindeki 256-bit Bearer korumalı canlı MCP köprüsüne bağlanır.
// - NogAi Studio kapalıyken çevrimdışı kipte çalışır: durumu, sohbetleri, ayarları ve skill'leri
//   doğrudan okur/yazar; istenirse NogAi Studio'yu başlatıp canlı köprü hazır olana dek bekler;
//   ayrıca kurulu NogAi Studio'yu kaynak koddan yerinde yamalayabilir ve sürüm paketi üretebilir.
const crypto = require('crypto');
const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
const readline = require('readline');
const { spawn } = require('child_process');

const WIN = process.platform === 'win32';
const MAC = process.platform === 'darwin';
const EV = os.homedir();

function statikAraclariYukle() {
  const adaylar = [
    path.join(__dirname, 'araclar.json'),
    path.join(__dirname, '..', 'lib', 'antigravity.js'),
  ];
  if (fs.existsSync(adaylar[0])) {
    return JSON.parse(fs.readFileSync(adaylar[0], 'utf8'));
  }
  if (fs.existsSync(adaylar[1])) {
    const { ARAC_SEMALARI } = require(adaylar[1]);
    return {
      surum: '1.20.2',
      araclar: ARAC_SEMALARI.map(({ function: f }) => ({
        name: f.name,
        description: f.description,
        inputSchema: f.parameters,
        annotations: f.annotations,
      })),
    };
  }
  return { surum: '1.20.2', araclar: [] };
}

const HAZIR = statikAraclariYukle();
const YONERGE = [
  "NogAi Studio'yu kodla ve MCP araçlarıyla tamamen kontrol eden köprü.",
  "1. Önce `nogai_durum` ile NogAi Studio'nun açık olup olmadığını, aktif klasörünü, sohbetini ve modelini gör.",
  "2. NogAi kapalıysa `nogai_uygulama_yonet(eylem='baslat')` ile başlatabilir veya doğrudan `nogai_sohbet_gonder` / `nogai_arac_calistir` / `nogai_kod_calistir` çağırarak otomatik başlatılmasını sağlayabilirsin.",
  "3. Tüm 55+ skill ve yerleşik araçlar için `nogai_arac_calistir` ve `nogai_skill_yonet`, onay/Turbo için `nogai_onay_yonet`, sınırsız canlı JS/VS Code API kontrolü için `nogai_kod_calistir` kullan.",
].join(' ');

/** NogAi Studio veri klasörünü (globalStorage/evren.evren-ajan) işletim sistemine göre bulur. */
function depoBul() {
  if (process.env.NOGAI_DEPO && fs.existsSync(process.env.NOGAI_DEPO)) return process.env.NOGAI_DEPO;
  if (process.env.NOGAI_BAGLANTI) return path.dirname(process.env.NOGAI_BAGLANTI);
  const tabanlar = WIN
    ? [process.env.APPDATA || path.join(EV, 'AppData', 'Roaming')]
    : MAC
      ? [path.join(EV, 'Library', 'Application Support')]
      : [process.env.XDG_CONFIG_HOME || path.join(EV, '.config')];
  const adaylar = [];
  for (const t of tabanlar) {
    // derle.py kuralı: NogAi Studio/User yoksa ve Evren Studio/User varsa Evren Studio kullanılır.
    const nogaiUser = path.join(t, 'NogAi Studio', 'User');
    const evrenUser = path.join(t, 'Evren Studio', 'User');
    const sira = !fs.existsSync(nogaiUser) && fs.existsSync(evrenUser)
      ? [evrenUser, nogaiUser]
      : [nogaiUser, evrenUser];
    for (const u of sira) adaylar.push(path.join(u, 'globalStorage', 'evren.evren-ajan'));
  }
  const canli = adaylar.find((d) => fs.existsSync(path.join(d, 'antigravity-mcp.json')));
  if (canli) return canli;
  const varOlan = adaylar.find((d) => fs.existsSync(d));
  return varOlan || adaylar[0];
}

/** Kurulu NogAi Studio yürütülebilir dosyasını, eklenti klasörünü ve gömülü Python'u bulur. */
function kurulumBul() {
  const adayKokler = [];
  if (process.env.NOGAI_KURULUM) adayKokler.push(process.env.NOGAI_KURULUM);
  if (WIN) {
    const lad = process.env.LOCALAPPDATA || path.join(EV, 'AppData', 'Local');
    adayKokler.push(path.join(lad, 'Programs', 'NogAi Studio'), path.join(lad, 'Programs', 'Evren Studio'));
  } else if (MAC) {
    adayKokler.push('/Applications/NogAi Studio.app', path.join(EV, 'Applications', 'NogAi Studio.app'));
  } else {
    adayKokler.push('/usr/share/nogai-studio', '/opt/nogai-studio');
  }
  for (const k of adayKokler) {
    if (!fs.existsSync(k)) continue;
    if (WIN) {
      const exe = ['NogAi Studio.exe', 'Evren Studio.exe'].map((a) => path.join(k, a)).find((f) => fs.existsSync(f)) || '';
      const eklenti = path.join(k, 'resources', 'app', 'extensions', 'evren-ajan');
      const py = path.join(k, 'python', 'python.exe');
      return { kok: k, exe, eklenti: fs.existsSync(eklenti) ? eklenti : '', python: fs.existsSync(py) ? py : '' };
    }
    if (MAC) {
      const exe = path.join(k, 'Contents', 'MacOS', 'Electron');
      const eklenti = path.join(k, 'Contents', 'Resources', 'app', 'extensions', 'evren-ajan');
      const py = path.join(k, 'Contents', 'Resources', 'python', 'bin', 'python3');
      return { kok: k, exe: fs.existsSync(exe) ? exe : '', eklenti: fs.existsSync(eklenti) ? eklenti : '', python: fs.existsSync(py) ? py : '' };
    }
    const exe = ['nogai-studio', 'nogai'].map((a) => path.join(k, a)).find((f) => fs.existsSync(f)) || '/usr/bin/nogai-studio';
    const eklenti = path.join(k, 'resources', 'app', 'extensions', 'evren-ajan');
    const py = path.join(k, 'python', 'bin', 'python3');
    return { kok: k, exe: fs.existsSync(exe) ? exe : '', eklenti: fs.existsSync(eklenti) ? eklenti : '', python: fs.existsSync(py) ? py : '' };
  }
  return { kok: '', exe: '', eklenti: '', python: '' };
}

/** Kaynak depo kökünü (c:\...\nogai) bulur. */
function kaynakDepoBul() {
  if (process.env.NOGAI_KAYNAK_KOK && fs.existsSync(path.join(process.env.NOGAI_KAYNAK_KOK, 'kaynak', 'extension', 'package.json'))) {
    return path.resolve(process.env.NOGAI_KAYNAK_KOK);
  }
  const aday = path.resolve(__dirname, '..', '..', '..');
  if (fs.existsSync(path.join(aday, 'kaynak', 'extension', 'package.json'))) return aday;
  if (fs.existsSync(path.join(process.cwd(), 'kaynak', 'extension', 'package.json'))) return process.cwd();
  return '';
}

function baglantiDosyasi() {
  return process.env.NOGAI_BAGLANTI || path.join(depoBul(), 'antigravity-mcp.json');
}

function baglantiOku() {
  const f = baglantiDosyasi();
  try {
    const b = JSON.parse(fs.readFileSync(f, 'utf8'));
    const m = /^http:\/\/127\.0\.0\.1:(\d+)\/mcp$/.exec(b.adres || '');
    if (m && /^[0-9a-f]{64}$/.test(b.belirtec || '')) {
      return { ...b, port: Number(m[1]) };
    }
  } catch { /* kapalı */ }
  return null;
}

function canliIstek(b, rpcGovde, zamanAsimiMs = 300000) {
  return new Promise((coz, at) => {
    const veri = Buffer.from(JSON.stringify(rpcGovde), 'utf8');
    const q = http.request({
      host: '127.0.0.1',
      port: b.port,
      path: '/mcp',
      method: 'POST',
      agent: false,
      timeout: zamanAsimiMs,
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': veri.length,
        Authorization: `Bearer ${b.belirtec}`,
      },
    }, (y) => {
      const parcalar = [];
      y.on('data', (d) => parcalar.push(d));
      y.on('error', at);
      y.on('end', () => {
        const metin = Buffer.concat(parcalar).toString('utf8');
        if (y.statusCode !== 200) return at(new Error(`HTTP ${y.statusCode}`));
        try {
          if (/event-stream/i.test(y.headers['content-type'] || '')) {
            const satir = metin.split('\n').reverse().find((s) => s.startsWith('data: '));
            if (!satir) return at(new Error('Boş SSE yanıtı'));
            return coz(JSON.parse(satir.slice(6)));
          }
          coz(JSON.parse(metin));
        } catch (e) {
          at(new Error(`NogAi yanıtı ayrıştırılamadı: ${e.message}`));
        }
      });
    });
    q.on('timeout', () => { q.destroy(new Error('Zaman aşımı')); });
    q.on('error', at);
    q.end(veri);
  });
}

async function canliBaglanti() {
  const b = baglantiOku();
  if (!b) return null;
  try {
    const y = await canliIstek(b, { jsonrpc: '2.0', id: 1, method: 'ping' }, 2500);
    if (y && y.result !== undefined) return b;
  } catch { /* eski kayıt */ }
  return null;
}

function temizOrtam() {
  const env = { ...process.env };
  for (const k of Object.keys(env)) {
    if (/^(ELECTRON_|VSCODE_|ANTIGRAVITY_)/.test(k)) delete env[k];
  }
  return env;
}

async function nogaiBaslat(klasor, bekleSn = 25) {
  const mevc = await canliBaglanti();
  if (mevc) return { zaten_acik: true, baglanti: mevc };
  const kur = kurulumBul();
  if (!kur.exe) throw new Error('Bu bilgisayarda kurulu NogAi Studio yürütülebilir dosyası bulunamadı.');
  const args = [];
  if (klasor && fs.existsSync(klasor)) args.push(path.resolve(klasor));
  const c = spawn(kur.exe, args, {
    detached: true,
    stdio: 'ignore',
    windowsHide: false,
    env: temizOrtam(),
    cwd: klasor && fs.existsSync(klasor) ? path.resolve(klasor) : EV,
  });
  c.unref();
  const bitis = Date.now() + Math.min(90, Math.max(3, Number(bekleSn) || 25)) * 1000;
  while (Date.now() < bitis) {
    await new Promise((r) => setTimeout(r, 600));
    const canli = await canliBaglanti();
    if (canli) return { baslatildi: true, pid: canli.pid, port: canli.port, klasor: canli.kok, surum: canli.surum };
  }
  return {
    baslatildi: true,
    uyari: 'NogAi Studio süreci başlatıldı ancak canlı MCP köprüsü henüz yanıt vermedi. Kurulu sürüm 1.20.2 öncesi ise önce nogai_uygulama_yonet(eylem="kurulu_yamala") çalıştırıp yeniden başlatın.',
  };
}

function sha256Dosya(p) {
  return crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
}

/** Kaynak depodaki kaynak/extension dosyalarını kurulu NogAi Studio'ya SHA-256 fark kontrolüyle atomik olarak yamalar. */
function kuruluYamala() {
  const kaynakKok = kaynakDepoBul();
  if (!kaynakKok) throw new Error('NogAi kaynak deposu (kaynak/extension) bulunamadı. NOGAI_KAYNAK_KOK ortam değişkenini ayarlayın.');
  const kaynakExt = path.join(kaynakKok, 'kaynak', 'extension');
  const kur = kurulumBul();
  if (!kur.eklenti) throw new Error('Kurulu NogAi Studio eklenti klasörü (resources/app/extensions/evren-ajan) bulunamadı.');

  const yedekKok = fs.mkdtempSync(path.join(os.tmpdir(), 'nogai-yama-yedek-'));
  const yazilan = [], eklenen = [];
  let degisen = 0, atlanan = 0;

  const gez = (d) => {
    const out = [];
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      if (e.name === '__pycache__' || e.name.endsWith('.pyc')) continue;
      const tam = path.join(d, e.name);
      if (e.isDirectory()) out.push(...gez(tam));
      else if (e.isFile()) out.push(tam);
    }
    return out;
  };

  try {
    for (const kaynakDosya of gez(kaynakExt)) {
      const goreli = path.relative(kaynakExt, kaynakDosya);
      const hedefDosya = path.join(kur.eklenti, goreli);
      const yeniOzet = sha256Dosya(kaynakDosya);
      if (fs.existsSync(hedefDosya) && sha256Dosya(hedefDosya) === yeniOzet) {
        atlanan++;
        continue;
      }
      fs.mkdirSync(path.dirname(hedefDosya), { recursive: true });
      if (fs.existsSync(hedefDosya)) {
        const ydk = path.join(yedekKok, goreli);
        fs.mkdirSync(path.dirname(ydk), { recursive: true });
        fs.copyFileSync(hedefDosya, ydk);
        yazilan.push([hedefDosya, ydk]);
      } else {
        eklenen.push(hedefDosya);
      }
      fs.copyFileSync(kaynakDosya, hedefDosya);
      degisen++;
    }
    // product.json tarih damgasını tazele ki VS Code eklenti önbelleği yeni sürümü anında görsün
    const prodYol = path.resolve(kur.eklenti, '..', '..', 'product.json');
    if (fs.existsSync(prodYol)) {
      try {
        const prod = JSON.parse(fs.readFileSync(prodYol, 'utf8'));
        prod.date = new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
        fs.writeFileSync(prodYol, JSON.stringify(prod, null, '\t'), 'utf8');
      } catch { /* yazma izni yoksa atla */ }
    }
    const yeniSurum = JSON.parse(fs.readFileSync(path.join(kur.eklenti, 'package.json'), 'utf8')).version;
    return { tamam: true, kurulu_eklenti: kur.eklenti, surum: yeniSurum, degisen, atlanan };
  } catch (e) {
    for (const [hedef, ydk] of yazilan) try { fs.copyFileSync(ydk, hedef); } catch { /* yoksay */ }
    for (const hedef of eklenen) try { fs.rmSync(hedef, { force: true }); } catch { /* yoksay */ }
    throw e;
  } finally {
    fs.rmSync(yedekKok, { recursive: true, force: true });
  }
}

function pythonBul() {
  const kur = kurulumBul();
  if (kur.python) return kur.python;
  if (WIN) {
    const lad = process.env.LOCALAPPDATA || path.join(EV, 'AppData', 'Local');
    const pyKlasor = path.join(lad, 'Programs', 'Python');
    if (fs.existsSync(pyKlasor)) {
      for (const d of fs.readdirSync(pyKlasor).sort().reverse()) {
        const p = path.join(pyKlasor, d, 'python.exe');
        if (fs.existsSync(p)) return p;
      }
    }
    if (fs.existsSync('C:\\Windows\\py.exe')) return 'C:\\Windows\\py.exe';
  }
  return 'python3';
}

function betikCalistir(komut, args, cwd) {
  return new Promise((coz, at) => {
    const c = spawn(komut, args, { cwd, windowsHide: true, env: temizOrtam() });
    let out = '', err = '';
    c.stdout.on('data', (d) => { out += d.toString('utf8'); });
    c.stderr.on('data', (d) => { err += d.toString('utf8'); });
    c.on('error', at);
    c.on('close', (kod) => {
      if (kod !== 0) return at(new Error(`Komut ${kod} koduyla kapandı:\n${(err || out).slice(-1500)}`));
      coz({ kod, cikti: out.trim(), hata: err.trim() });
    });
  });
}

// ------------------------------------------------------------------ Çevrimdışı (Offline) İşleyiciler
function cevrimdisiAyarOku(depo) {
  const f = path.join(depo, 'ayarlar.json');
  try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return {}; }
}

function cevrimdisiAyarYaz(depo, yama) {
  fs.mkdirSync(depo, { recursive: true });
  const f = path.join(depo, 'ayarlar.json');
  const mevcut = cevrimdisiAyarOku(depo);
  const yeni = { ...mevcut, ...yama };
  const gecici = `${f}.tmp`;
  fs.writeFileSync(gecici, JSON.stringify(yeni, null, 2), 'utf8');
  fs.renameSync(gecici, f);
  return yeni;
}

function cevrimdisiSohbetler(depo) {
  const kl = path.join(depo, 'sohbetler');
  if (!fs.existsSync(kl)) return [];
  return fs.readdirSync(kl)
    .filter((f) => /^[\w-]+\.json$/.test(f))
    .map((f) => {
      try { return JSON.parse(fs.readFileSync(path.join(kl, f), 'utf8')); } catch { return null; }
    })
    .filter(Boolean)
    .sort((a, b) => (b.zaman || 0) - (a.zaman || 0));
}

async function cevrimdisiCagir(ad, a = {}) {
  const depo = depoBul();
  const kur = kurulumBul();
  const kuruluSurum = kur.eklenti && fs.existsSync(path.join(kur.eklenti, 'package.json'))
    ? JSON.parse(fs.readFileSync(path.join(kur.eklenti, 'package.json'), 'utf8')).version
    : 'bilinmiyor';

  switch (ad) {
    case 'nogai_durum': {
      const ayar = cevrimdisiAyarOku(depo);
      const sohbetler = cevrimdisiSohbetler(depo);
      return {
        bagli: false,
        kip: 'cevrimdisi',
        kurulu: !!kur.exe,
        kurulu_yol: kur.exe,
        kurulu_surum: kuruluSurum,
        depo_klasoru: depo,
        kayitli_sohbet_sayisi: sohbetler.length,
        aktif_saglayici: ayar.saglayici || 'evren',
        calisma: ayar.calisma || 'akademik',
        plan_kipi: ayar.kip || 'planlama',
        antigravity_ayar: ayar.antigravity || { acik: true, onayKipi: 'otomatik', kodCalistir: true },
        ipucu: "NogAi Studio şu an kapalı. Başlatmak için nogai_uygulama_yonet(eylem='baslat') çağırın veya doğrudan nogai_sohbet_gonder / nogai_arac_calistir kullanın (otomatik başlatır).",
        ...(a.ayrinti ? { son_sohbetler: sohbetler.slice(0, 15).map((s) => ({ id: s.id, baslik: s.baslik, zaman: s.zaman, kok: s.kok })) } : {}),
      };
    }
    case 'nogai_uygulama_yonet': {
      if (a.eylem === 'baslat') return nogaiBaslat(a.klasor, a.bekle_sn);
      if (a.eylem === 'kurulu_yamala') return kuruluYamala();
      if (a.eylem === 'kapat') return { tamam: true, mesaj: 'NogAi Studio zaten kapalı.' };
      throw new Error(`NogAi Studio kapalıyken '${a.eylem}' yapılamaz. Önce eylem='baslat' çağırın.`);
    }
    case 'nogai_guncelleme': {
      if (a.eylem === 'surum_paketle') return surumPaketleCalistir();
      const kaynakKok = kaynakDepoBul();
      if (a.eylem === 'denetle' && kaynakKok && fs.existsSync(path.join(kaynakKok, 'uygulama.json'))) {
        const uyg = JSON.parse(fs.readFileSync(path.join(kaynakKok, 'uygulama.json'), 'utf8'));
        return { kurulu_surum: kuruluSurum, depo_surumu: uyg.surum, fark: uyg.fark || null };
      }
      throw new Error("Çevrimdışı güncelleme için NogAi Studio'yu başlatın veya kaynak depodan nogai_uygulama_yonet(eylem='kurulu_yamala') çalıştırın.");
    }
    case 'nogai_sohbet_listele': {
      const q = String(a.arama || '').trim().toLocaleLowerCase('tr');
      const kl = a.klasor ? path.resolve(String(a.klasor)).toLowerCase() : '';
      const tum = cevrimdisiSohbetler(depo).filter((s) => {
        if (kl && String(s.kok || '').toLowerCase() !== kl) return false;
        if (!q) return true;
        const metin = (s.ogeler || []).map((o) => o.metin || '').join('\n').toLocaleLowerCase('tr');
        return (s.baslik || '').toLocaleLowerCase('tr').includes(q) || metin.includes(q);
      });
      const bas = Math.max(0, Number(a.bas) || 0), adet = Math.min(200, Math.max(1, Number(a.adet) || 30));
      return {
        toplam: tum.length,
        kip: 'cevrimdisi',
        sohbetler: tum.slice(bas, bas + adet).map((s) => ({ id: s.id, baslik: s.baslik, zaman: s.zaman, kok: s.kok })),
      };
    }
    case 'nogai_sohbet_oku': {
      const sohbetler = cevrimdisiSohbetler(depo);
      const hedef = a.id
        ? JSON.parse(fs.readFileSync(path.join(depo, 'sohbetler', `${path.basename(String(a.id))}.json`), 'utf8'))
        : sohbetler[0];
      if (!hedef) throw new Error('Okunacak kayıtlı sohbet bulunamadı.');
      const sinir = a.son_kac_oge === 0 ? 0 : Math.max(1, Number(a.son_kac_oge) || 50);
      return {
        id: hedef.id,
        baslik: hedef.baslik,
        zaman: hedef.zaman,
        kok: hedef.kok,
        kip: 'cevrimdisi',
        plan: hedef.plan || [],
        toplam_oge: (hedef.ogeler || []).length,
        ogeler: sinir ? (hedef.ogeler || []).slice(-sinir) : (hedef.ogeler || []),
      };
    }
    case 'nogai_sohbet_yonet': {
      if (a.eylem === 'sil' && a.id) {
        const f = path.join(depo, 'sohbetler', `${path.basename(String(a.id))}.json`);
        fs.rmSync(f, { force: true });
        return { tamam: true, silinen_id: a.id };
      }
      if (a.eylem === 'adlandir' && a.id && a.baslik) {
        const f = path.join(depo, 'sohbetler', `${path.basename(String(a.id))}.json`);
        const s = JSON.parse(fs.readFileSync(f, 'utf8'));
        s.baslik = String(a.baslik).trim().slice(0, 120);
        fs.writeFileSync(f, JSON.stringify(s), 'utf8');
        return { tamam: true, id: a.id, baslik: s.baslik };
      }
      throw new Error(`'${a.eylem}' işlemi için NogAi Studio açık olmalıdır.`);
    }
    case 'nogai_ayar_ve_model': {
      if (a.eylem === 'oku') return { kip: 'cevrimdisi', ayarlar: cevrimdisiAyarOku(depo) };
      if (a.eylem === 'yaz') {
        const yama = {};
        if (a.saglayici) yama.saglayici = a.saglayici;
        if (a.kip) yama.kip = a.kip;
        if (a.calisma) yama.calisma = a.calisma;
        if (a.onay_kipi) yama.onayKipi = a.onay_kipi;
        if (a.sicaklik !== undefined) yama.sicaklik = Number(a.sicaklik);
        if (a.en_cok_adim !== undefined) yama.enCokAdim = Number(a.en_cok_adim);
        if (a.cikti_klasoru !== undefined) yama.ciktiKlasoru = a.cikti_klasoru;
        if (a.model && a.saglayici) {
          const mev = cevrimdisiAyarOku(depo);
          yama.saglayicilar = { ...(mev.saglayicilar || {}), [a.saglayici]: { ...((mev.saglayicilar || {})[a.saglayici] || {}), model: a.model } };
        }
        const g = cevrimdisiAyarYaz(depo, yama);
        return { tamam: true, kip: 'cevrimdisi', saglayici: g.saglayici, plan_kipi: g.kip };
      }
      throw new Error(`'${a.eylem}' işlemi için NogAi Studio açık olmalıdır.`);
    }
    case 'nogai_skill_yonet': {
      const ayar = cevrimdisiAyarOku(depo);
      const skillKokler = [
        kur.eklenti && path.join(kur.eklenti, 'skills'),
        kaynakDepoBul() && path.join(kaynakDepoBul(), 'kaynak', 'extension', 'skills'),
        path.join(depo, 'skills'),
      ].filter((x) => x && fs.existsSync(x));
      if (a.eylem === 'listele') {
        const gorulen = new Map();
        for (const skKok of skillKokler) {
          const hazir = !skKok.startsWith(depo);
          for (const id of fs.readdirSync(skKok).sort()) {
            if (gorulen.has(id) || !fs.existsSync(path.join(skKok, id, 'SKILL.md'))) continue;
            let mj = {};
            try { mj = JSON.parse(fs.readFileSync(path.join(skKok, id, 'skill.json'), 'utf8')); } catch { mj = {}; }
            const sa = (ayar.skill || {})[id] || {};
            gorulen.set(id, {
              id,
              baslik: mj.baslik || id,
              surum: mj.surum || '1.0.0',
              hazir,
              etkin: sa.etkin ?? (hazir && !mj.istegeBagli),
              araclar: (mj.araclar || []).map((x) => x.ad),
            });
          }
        }
        return { kip: 'cevrimdisi', toplam: gorulen.size, skiller: [...gorulen.values()] };
      }
      if (a.eylem === 'etkinlestir' || a.eylem === 'kapat') {
        if (!a.id) throw new Error("'id' gerekli.");
        const etkin = a.eylem === 'etkinlestir';
        const mevcutSkill = ayar.skill || {};
        cevrimdisiAyarYaz(depo, { skill: { ...mevcutSkill, [a.id]: { ...(mevcutSkill[a.id] || {}), etkin, incelendi: true } } });
        return { tamam: true, kip: 'cevrimdisi', id: a.id, etkin };
      }
      if (a.eylem === 'oku' && a.id) {
        for (const skKok of skillKokler) {
          const kl = path.join(skKok, String(a.id));
          if (!fs.existsSync(path.join(kl, 'SKILL.md'))) continue;
          if (a.dosya) {
            const p = path.resolve(kl, String(a.dosya));
            if (!p.startsWith(kl + path.sep)) throw new Error('Skill klasörü dışına çıkılamaz.');
            return { id: a.id, dosya: a.dosya, icerik: fs.readFileSync(p, 'utf8') };
          }
          let mj = {};
          try { mj = JSON.parse(fs.readFileSync(path.join(kl, 'skill.json'), 'utf8')); } catch { mj = {}; }
          return { id: a.id, klasor: kl, skill_json: mj, yonerge: fs.readFileSync(path.join(kl, 'SKILL.md'), 'utf8') };
        }
        throw new Error(`'${a.id}' skill'i bulunamadı.`);
      }
      throw new Error(`'${a.eylem}' için NogAi Studio açık olmalıdır.`);
    }
    default:
      throw new Error(`NogAi Studio şu an kapalı. Önce nogai_uygulama_yonet(eylem='baslat') çağırın.`);
  }
}

async function surumPaketleCalistir() {
  const kaynakKok = kaynakDepoBul();
  if (!kaynakKok) throw new Error('NogAi kaynak deposu bulunamadı.');
  const py = pythonBul();
  const r1 = await betikCalistir(py, [path.join(kaynakKok, 'araclar', 'surum_paketle.py')], kaynakKok);
  const r2 = await betikCalistir(py, [path.join(kaynakKok, 'araclar', 'katalog.py')], kaynakKok);
  const uyg = JSON.parse(fs.readFileSync(path.join(kaynakKok, 'uygulama.json'), 'utf8'));
  return { tamam: true, surum: uyg.surum, fark: uyg.fark, paketleme_ciktisi: r1.cikti, katalog_ciktisi: r2.cikti };
}

// ------------------------------------------------------------------ Ana Yönlendirici (Canlı + Otomatik Başlatma + Çevrimdışı)
const OTOMATIK_BASLATAN = new Set(['nogai_sohbet_gonder', 'nogai_arac_calistir', 'nogai_kod_calistir']);

async function aracCagir(ad, args = {}) {
  // Hem canlı hem çevrimdışı modda doğrudan sunucu sürecinin yürüttüğü özel işlemler
  if (ad === 'nogai_uygulama_yonet' && args.eylem === 'kurulu_yamala') {
    const sonuc = kuruluYamala();
    const canli = await canliBaglanti();
    if (canli) {
      await canliIstek(canli, { jsonrpc: '2.0', id: 99, method: 'tools/call', params: { name: 'nogai_uygulama_yonet', arguments: { eylem: 'yeniden_yukle' } } }, 5000).catch(() => {});
      sonuc.canli_pencere_yenilendi = true;
    }
    return sonuc;
  }
  if (ad === 'nogai_guncelleme' && args.eylem === 'surum_paketle') {
    return surumPaketleCalistir();
  }

  let canli = await canliBaglanti();
  if (!canli && OTOMATIK_BASLATAN.has(ad) && args.otomatik_baslat !== false) {
    await nogaiBaslat(args.klasor, 25);
    canli = await canliBaglanti();
  }

  if (canli) {
    const y = await canliIstek(canli, {
      jsonrpc: '2.0',
      id: Date.now(),
      method: 'tools/call',
      params: { name: ad, arguments: args },
    });
    if (y.error) throw new Error(y.error.message || 'MCP hatası');
    return y.result;
  }

  const sonuc = await cevrimdisiCagir(ad, args);
  return {
    content: [{ type: 'text', text: typeof sonuc === 'string' ? sonuc : JSON.stringify(sonuc, null, 2) }],
  };
}

// ------------------------------------------------------------------ JSON-RPC 2.0 Stdio Döngüsü
const yaz = (m) => process.stdout.write(JSON.stringify(m) + '\n');

async function iletiIsle(m) {
  if (m.id === undefined || !m.method) return;
  const yanit = (result) => yaz({ jsonrpc: '2.0', id: m.id, result });
  if (m.method === 'initialize') {
    return yanit({
      protocolVersion: m.params?.protocolVersion || '2025-06-18',
      capabilities: { tools: { listChanged: true }, resources: {} },
      serverInfo: { name: 'nogai-kontrol', title: 'NogAi Studio Tam Kontrol MCP', version: HAZIR.surum },
      instructions: YONERGE,
    });
  }
  if (m.method === 'ping') return yanit({});
  if (m.method === 'tools/list') {
    const canli = await canliBaglanti();
    if (canli) {
      try {
        const y = await canliIstek(canli, m, 5000);
        if (y?.result?.tools) return yaz({ jsonrpc: '2.0', id: m.id, result: y.result });
      } catch { /* statik şemaya düş */ }
    }
    return yanit({ tools: HAZIR.araclar });
  }
  if (m.method === 'resources/list') {
    return yanit({
      resources: [
        { uri: 'nogai://durum', name: 'NogAi Studio Anlık Durum', mimeType: 'application/json', description: 'Kurulum, aktif sohbet, klasör, model ve ayar özeti' },
        { uri: 'nogai://ayarlar', name: 'NogAi Studio Ayarları', mimeType: 'application/json', description: 'Kayıtlı kullanıcı ayarları (anahtarsız)' },
      ],
    });
  }
  if (m.method === 'resources/read') {
    const uri = m.params?.uri || '';
    try {
      if (uri === 'nogai://durum') {
        const r = await aracCagir('nogai_durum', { ayrinti: true });
        return yanit({ contents: [{ uri, mimeType: 'application/json', text: r.content?.[0]?.text || '{}' }] });
      }
      if (uri === 'nogai://ayarlar') {
        const r = await aracCagir('nogai_ayar_ve_model', { eylem: 'oku' });
        return yanit({ contents: [{ uri, mimeType: 'application/json', text: r.content?.[0]?.text || '{}' }] });
      }
    } catch (e) {
      return yaz({ jsonrpc: '2.0', id: m.id, error: { code: -32000, message: e.message } });
    }
    return yaz({ jsonrpc: '2.0', id: m.id, error: { code: -32602, message: `Bilinmeyen kaynak: ${uri}` } });
  }
  if (m.method === 'tools/call') {
    try {
      const sonuc = await aracCagir(m.params?.name, m.params?.arguments || {});
      if (sonuc && Array.isArray(sonuc.content)) return yanit(sonuc);
      return yanit({ content: [{ type: 'text', text: typeof sonuc === 'string' ? sonuc : JSON.stringify(sonuc, null, 2) }] });
    } catch (e) {
      return yanit({ isError: true, content: [{ type: 'text', text: `Hata: ${e.message}` }] });
    }
  }
  yaz({ jsonrpc: '2.0', id: m.id, error: { code: -32601, message: `Desteklenmeyen yöntem: ${m.method}` } });
}

if (require.main === module) {
  const kuyruk = new Set();
  readline.createInterface({ input: process.stdin }).on('line', (satir) => {
    let m;
    try { m = JSON.parse(satir); } catch { return; }
    const p = iletiIsle(m).catch((e) => process.stderr.write(`[nogai-kontrol] ${e.message}\n`)).finally(() => kuyruk.delete(p));
    kuyruk.add(p);
  }).on('close', () => Promise.allSettled([...kuyruk]).then(() => process.exit(0)));
}

module.exports = { depoBul, kurulumBul, kaynakDepoBul, baglantiOku, canliBaglanti, kuruluYamala, aracCagir, iletiIsle };
