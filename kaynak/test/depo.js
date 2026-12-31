'use strict';
// node test/depo.js : depoya gönderme, indirme ve sürüm bulma. Gerçek Git, yerel HTTP sunucusu ve sahte GitHub API'siyle çalışır; internet gerekmez.
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path'), http = require('http'), { spawn, execFileSync } = require('child_process');
const { Git } = require('../extension/lib/git'), { Depolar, coz } = require('../extension/lib/depo'), { Ajan } = require('../extension/lib/ajan'), { Site } = require('../extension/lib/site');

const T = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'evren-depo-t-'))), SUNUCU = path.join(T, 'sunucu'), ANAHTAR = 'deneme-anahtari-1';
process.env.GIT_CONFIG_GLOBAL = path.join(T, 'gitconfig'); fs.writeFileSync(process.env.GIT_CONFIG_GLOBAL, '');
process.env.NO_PROXY = process.env.no_proxy = '127.0.0.1,localhost';
const g = (cwd, ...a) => execFileSync('git', ['-c', 'user.name=Baskasi', '-c', 'user.email=b@x', ...a], { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
const yaz = (k, l) => { for (const [f, t] of Object.entries(l)) { fs.mkdirSync(path.dirname(path.join(k, f)), { recursive: true }); fs.writeFileSync(path.join(k, f), t); } return k; };
const klasor = (ad, l) => { const k = path.join(T, ad); fs.mkdirSync(k); return yaz(k, l); };
const depolar = { 'ali/ozel': { private: true }, 'ali/dolu': { private: false }, 'veli/salt': { private: false, yazar: false } }, istekler = [];
const kur = (ad) => { const d = path.join(SUNUCU, ad + '.git'); fs.mkdirSync(d, { recursive: true }); g(d, 'init', '-q', '--bare', '-b', 'main'); g(d, 'config', 'http.receivepack', 'true'); return d; };
const uzakta = (ad, dal = 'main') => g(path.join(SUNUCU, ad + '.git'), 'ls-tree', '-r', '--name-only', dal).split('\n');
const icerik = (ad, f, dal = 'main') => g(path.join(SUNUCU, ad + '.git'), 'show', `${dal}:${f}`);
/** Başkasının depoya yaptığı değişiklik. */
const baskasi = (ad, l) => { const k = fs.mkdtempSync(path.join(T, 'b-')); g(T, 'clone', '-q', path.join(SUNUCU, ad + '.git'), k); yaz(k, l); g(k, 'add', '-A'); g(k, 'commit', '-qm', 'baskasi'); g(k, 'push', '-q', 'origin', 'HEAD:main'); };

const sunucu = http.createServer((q, y) => {
  const u = new URL(q.url, 'http://x'), yetki = q.headers.authorization || '', json = (d, j, b = {}) => { y.writeHead(d, { 'content-type': 'application/json', ...b }); y.end(JSON.stringify(j)); };
  if (u.pathname.startsWith('/api/v3')) {
    if (yetki !== `Bearer ${ANAHTAR}`) return json(401, { message: 'Bad credentials' });
    const yol = u.pathname.slice(7); let gv = '';
    q.on('data', (d) => { gv += d; }); return q.on('end', () => {
      if (yol === '/user') return json(200, { login: 'ali', id: 7, name: 'Ali' }, { 'x-oauth-scopes': 'repo, workflow' });
      if (yol === '/user/repos' && q.method === 'POST') { const j = JSON.parse(gv); istekler.push(j); kur('ali/' + j.name); depolar['ali/' + j.name] = { private: j.private }; return json(201, {}); }
      if (yol === '/user/repos') return json(200, Object.entries(depolar).map(([full_name, d]) => ({ full_name, private: d.private })));
      const d = depolar[yol.replace('/repos/', '')]; return d ? json(200, { private: d.private, permissions: { push: d.yazar !== false } }) : json(404, { message: 'Not Found' });
    });
  }
  const m = /^\/([\w-]+\/[\w-]+)\.git\//.exec(u.pathname), ozel = m && depolar[m[1]]?.private, giris = yetki === 'Basic ' + Buffer.from(`x-access-token:${ANAHTAR}`).toString('base64');
  if (!m || !fs.existsSync(path.join(SUNUCU, m[1] + '.git'))) { y.statusCode = 404; return y.end(); }
  if ((ozel || /receive-pack/.test(q.url)) && !giris) { y.writeHead(401, { 'www-authenticate': 'Basic realm="x"' }); return y.end(); }
  const c = spawn('git', ['http-backend'], { env: { ...process.env, GIT_PROJECT_ROOT: SUNUCU, GIT_HTTP_EXPORT_ALL: '1', PATH_INFO: u.pathname, QUERY_STRING: u.search.slice(1), REQUEST_METHOD: q.method, CONTENT_TYPE: q.headers['content-type'] || '', REMOTE_USER: giris ? 'ali' : '', HTTP_CONTENT_ENCODING: q.headers['content-encoding'] || '', GIT_PROTOCOL: q.headers['git-protocol'] || '' } });
  q.pipe(c.stdin); let bas = Buffer.alloc(0), acik = false;
  c.stdout.on('data', (d) => { if (acik) return y.write(d); bas = Buffer.concat([bas, d]); const n = bas.indexOf('\r\n\r\n'); if (n < 0) return; acik = true; for (const s of bas.subarray(0, n).toString().split('\r\n')) { const [k, v] = s.split(': '); if (k === 'Status') y.statusCode = parseInt(v, 10); else y.setHeader(k, v); } y.write(bas.subarray(n + 4)); });
  c.on('close', () => y.end());
});

(async () => {
  assert.deepEqual(coz('ali/x'), { adres: null, yol: 'ali/x', dal: '' }); assert.deepEqual(coz('https://github.com/ali/x/tree/gelis/a'), { adres: 'https://github.com', yol: 'ali/x', dal: 'gelis/a' });
  assert.equal(coz('git@github.com:ali/x.git').yol, 'ali/x'); assert.equal(coz('github.com/ali/x.git').adres, 'https://github.com'); assert.equal(coz('https://ali:sifre@github.com/ali/x').adres, 'https://github.com');
  for (const x of ['', '../x', 'a/../b', '-x/y', 'http://ornek.com/a/b', 'a b/c', '--upload-pack=x']) assert.throws(() => coz(x), undefined, x);

  await new Promise((r) => sunucu.listen(0, '127.0.0.1', r));
  const adres = `http://127.0.0.1:${sunucu.address().port}`, kasa = new Map(), ayarlar = { v: { onayKipi: 'sor', rag: { motor: 'kapali' }, kip: 'hizli', ciktiKlasoru: 'ciktilar' }, kaydet(y) { Object.assign(this.v, y); }, kasa: { get: async (k) => kasa.get(k), store: async (k, x) => kasa.set(k, x), delete: async (k) => kasa.delete(k) } };
  const git = new Git(path.join(T, 'git-prog')), d = new Depolar({ ayarlar, git }), sn = new AbortController().signal;
  kur('ali/ozel'); kur('ali/dolu'); kur('veli/salt'); baskasi('ali/dolu', { 'README.md': 'uzak', 'LICENSE': 'L', 'a.txt': 'eski' });

  await assert.rejects(d.hesapEkle({ tur: 'github', adres, anahtar: 'yanlis' }), /geçersiz/); assert.equal(kasa.size, 0);
  const hesap = await d.hesapEkle({ tur: 'github', adres, anahtar: ANAHTAR }); assert.equal(hesap.kullanici, 'ali'); assert(!JSON.stringify(ayarlar.v).includes(ANAHTAR));
  assert.equal(d.hedef('dolu').url, `${adres}/ali/dolu`); assert.equal((await d.depolarim('do')).length, 1);

  // ajan üzerinden: onay kartı, reddedince hiçbir iz kalmaz
  let kart = [], izin = true, turbo = false; const kopru = { oge() {}, plan() {}, turbo: () => turbo, onay: async (o, i) => { kart.push({ ...o.onay, risk: i.risk, anahtar: i.anahtar }); return { izin, hep: false }; } };
  const ajan = (kok) => new Ajan({ ayarlar, skiller: { etkinler: () => [], aracHaritasi: () => new Map() }, rag: { motor: 'kapali' }, python: {}, kok, kopru, depolar: d }), kos = (k, ad, a) => { const j = ajan(k); j.araclar(); return j.aracKos(ad, a, sn); };
  const k1 = klasor('proje bir', { 'a.txt': '1', 'Türkçe ad.txt': 'ğ', '.env': 'S=1', 'node_modules/x/i.js': 'x', 'veri/yonetici-parolasi.txt': 'p' });
  izin = false; assert.match(await kos(k1, 'depo_gonder', { depo: 'ali/ozel', mesaj: 'ilk' }), /izin vermedi/); assert(!fs.existsSync(path.join(k1, '.git'))); assert.equal(g(path.join(SUNUCU, 'ali/ozel.git'), 'branch'), '');
  assert.match(kart[0].ayrinti, /ozel/); assert.match(kart[0].ayrinti, /\+ Türkçe ad\.txt/); assert.match(kart[0].ayrinti, /Gönderilmeyecek: .*\.env/); assert(kart[0].hep);
  izin = turbo = true; let r = await kos(k1, 'depo_gonder', { depo: 'ali/ozel', mesaj: 'ilk' }); assert.match(r, /2 dosya .*gönderildi/); assert.equal(kart.length, 2, 'Turbo açıkken de sorulur'); turbo = false;
  assert.deepEqual(uzakta('ali/ozel').sort(), ['T\\303\\274rk\\303\\247e ad.txt', 'a.txt'].map((x) => x).sort((a, b) => a.localeCompare(b)).map((x) => (x.startsWith('T') ? '"' + x + '"' : x)).sort());
  assert.equal(g(k1, 'log', '-1', '--format=%an %ae %s'), 'Ali 7+ali@users.noreply.github.com ilk'); assert.equal(g(k1, 'status', '--porcelain', '-uno'), ''); assert.equal(g(k1, 'config', 'remote.origin.url'), `${adres}/ali/ozel.git`); assert.equal(g(k1, 'config', 'core.bare'), 'false');
  assert(!fs.readFileSync(path.join(k1, '.git/config'), 'utf8').includes(ANAHTAR)); assert.equal(g(k1, 'for-each-ref', '--format=%(refname)', 'refs/evren'), '');

  // bağlı klasör: depo adı gerekmez; değişen ve silinen; değişiklik yoksa gönderilmez
  fs.rmSync(path.join(k1, 'Türkçe ad.txt')); yaz(k1, { 'a.txt': '2', 'b/c.txt': 'c' }); kart = [];
  r = await kos(k1, 'depo_gonder', { mesaj: 'ikinci' }); assert.match(r, /3 dosya/); assert.deepEqual(uzakta('ali/ozel'), ['a.txt', 'b/c.txt']); assert.match(kart[0].ayrinti, /1 yeni, 1 değişen, 1 silinen/);
  assert.match(await kos(k1, 'depo_gonder', { mesaj: 'x' }), /yeni değişiklik yok/); assert.equal(kart.length, 1);

  // dolu depoya ilk gönderim: depodaki dosyalar silinmez, klasöre de gelir
  const k2 = klasor('k2', { 'a.txt': 'yeni', 'z.txt': 'z' }); r = await kos(k2, 'depo_gonder', { depo: 'dolu', mesaj: 'm' });
  assert.deepEqual(uzakta('ali/dolu'), ['LICENSE', 'README.md', 'a.txt', 'z.txt']); assert.equal(icerik('ali/dolu', 'a.txt'), 'yeni'); assert.equal(fs.readFileSync(path.join(k2, 'README.md'), 'utf8'), 'uzak'); assert.equal(g(k2, 'status', '--porcelain'), ''); assert.match(kart.at(-1).ayrinti, /HERKESE AÇIK/);

  // depo ilerlemiş: çakışmasız birleşir; çakışınca hiçbir şey gitmez, dosyalar durur, kullanıcı seçince gider
  baskasi('ali/dolu', { 'yeni.txt': 'y' }); yaz(k2, { 'z.txt': 'z2' }); r = await kos(k2, 'depo_gonder', { mesaj: 'm2' }); assert.match(r, /birleştirildi/); assert(fs.existsSync(path.join(k2, 'yeni.txt'))); assert.equal(icerik('ali/dolu', 'z.txt'), 'z2');
  baskasi('ali/dolu', { 'a.txt': 'onlar' }); yaz(k2, { 'a.txt': 'biz' }); const once = g(path.join(SUNUCU, 'ali/dolu.git'), 'rev-parse', 'main');
  r = await kos(k2, 'depo_gonder', { mesaj: 'm3' }); assert.match(r, /Hata: .*a\.txt.*gönderilmedi/); assert.equal(g(path.join(SUNUCU, 'ali/dolu.git'), 'rev-parse', 'main'), once); assert.equal(fs.readFileSync(path.join(k2, 'a.txt'), 'utf8'), 'biz'); assert.equal(g(k2, 'status', '--porcelain'), '');
  r = await kos(k2, 'depo_gonder', { mesaj: 'm3', cakisma: 'benimki' }); assert.match(r, /gönderildi/); assert.equal(icerik('ali/dolu', 'a.txt'), 'biz');

  // sormadan gönder: yalnız ayarlardan; anahtara benzeyen metinde yine sorulur, "hep izin ver" çıkmaz
  d.eslesmeYaz({ kok: k2, depo: 'ali/dolu', dogrudan: true }); kart = []; yaz(k2, { 'q.txt': 'q' }); r = await kos(k2, 'depo_gonder', { depo: 'ali/dolu', mesaj: 'd' }); assert.match(r, /gönderildi/); assert.equal(kart.length, 0); assert(d.esles(k2).dogrudan);
  yaz(k2, { 'kod.py': 'K = "ghp_' + 'a1B2'.repeat(9) + '"' }); izin = false; r = await kos(k2, 'depo_gonder', { mesaj: 's' }); assert.match(r, /izin vermedi/); assert.match(kart[0].ayrinti, /DİKKAT[\s\S]*kod\.py/); assert.equal(kart[0].hep, false); assert.equal(g(k2, 'status', '--porcelain'), '?? kod.py'); fs.rmSync(path.join(k2, 'kod.py')); izin = true;
  kart = []; yaz(k2, { 'q.txt': 'q2' }); await kos(k2, 'depo_gonder', { mesaj: 's', dal: 'baska' }); assert.equal(kart.length, 1, 'başka dal sorulur'); assert.equal(icerik('ali/dolu', 'q.txt', 'baska'), 'q2'); assert.equal(icerik('ali/dolu', 'q.txt'), 'q');

  // yeni depo özel açılır; içteki ayrı depo ve yazma izni olmayan depo
  const k3 = klasor('k3', { 'a.txt': 'a' }); fs.mkdirSync(path.join(k3, 'ic')); g(path.join(k3, 'ic'), 'init', '-q'); yaz(k3, { 'ic/x': 'x' }); g(path.join(k3, 'ic'), 'add', '-A'); g(path.join(k3, 'ic'), 'commit', '-qm', 'i');
  assert.match(await kos(k3, 'depo_gonder', { depo: 'veli/salt', mesaj: 'm' }), /yazma izniniz yok/); r = await kos(k3, 'depo_gonder', { depo: 'yepyeni', mesaj: 'm' }); assert.match(r, /özel olarak açıldı/); assert.deepEqual(istekler, [{ name: 'yepyeni', private: true }]); assert.deepEqual(uzakta('ali/yepyeni'), ['a.txt']); assert.match(r, /ic\/ \(ayrı depo\)/);
  assert.match(await kos(path.join(k3), 'depo_gonder', { klasor: '../k2', mesaj: 'm' }), /dışında/); fs.mkdirSync(path.join(k3, 'alt')); assert.match(await kos(k3, 'depo_gonder', { klasor: 'alt', depo: 'ali/ozel', mesaj: 'm' }), /parçası/);

  // indirme: hesap olmadan herkese açık, hesapla özel; güncelleme; yerel değişiklik korunur
  const k4 = klasor('k4', {}); r = await kos(k4, 'depo_indir', { depo: 'ali/ozel' }); assert.match(r, /indirildi/); assert.equal(fs.readFileSync(path.join(k4, 'ozel/a.txt'), 'utf8'), '2');
  assert.match(await kos(k4, 'depo_indir', { depo: 'ali/ozel' }), /zaten güncel/); baskasi('ali/ozel', { 'n.txt': 'n' }); assert.match(await kos(k4, 'depo_indir', { depo: 'ali/ozel' }), /1 dosya değişti/); assert(fs.existsSync(path.join(k4, 'ozel/n.txt')));
  baskasi('ali/ozel', { 'n.txt': 'n2' }); yaz(k4, { 'ozel/n.txt': 'benim' }); assert.match(await kos(k4, 'depo_indir', { depo: 'ali/ozel' }), /hem burada hem depoda.*n\.txt/); assert.equal(fs.readFileSync(path.join(k4, 'ozel/n.txt'), 'utf8'), 'benim');
  // sığ inmiş klasör kendi deposuna ve başka depoya gönderilebilir
  assert.equal(g(path.join(k4, 'ozel'), 'rev-parse', '--is-shallow-repository'), 'true'); r = await kos(k4, 'depo_gonder', { klasor: 'ozel', depo: 'kopya', mesaj: 'k' }); assert.match(r, /özel olarak açıldı/); assert.equal(icerik('ali/kopya', 'n.txt'), 'benim');
  assert.match(await kos(k4, 'depo_indir', { depo: 'ali/yok' }), /bulunamadı/); assert(!fs.existsSync(path.join(k4, 'yok'))); assert.match(await kos(k4, 'depo_indir', { depo: 'ali/dolu', klasor: '../disari' }), /dışında/); yaz(k4, { 'dolu/x': 'x' }); assert.match(await kos(k4, 'depo_indir', { depo: 'ali/dolu' }), /boş değil/); assert(fs.existsSync(path.join(k4, 'dolu/x')));
  await d.hesapSil(hesap.id); assert.equal(kasa.size, 0); assert.match(await kos(k4, 'depo_indir', { depo: `${adres}/ali/dolu`, klasor: 'acik' }), /indirildi/); assert.match(await kos(k4, 'depo_indir', { depo: `${adres}/ali/ozel`, klasor: 'gizli' }), /özel/); assert.match(await kos(k2, 'depo_gonder', { mesaj: 'm' }), /bağlı hesap yok/);
  assert.match(await kos(k2, 'depo_bilgi', {}), /Bağlı hesaplar: yok/); assert.throws(() => d.klasorDenetle(os.homedir()));
  assert.deepEqual(fs.readdirSync(os.tmpdir()).filter((x) => /^evren-depo-(?!t-)/.test(x)), [], 'geçici klasör kalmamalı');
  console.log('depo tamam');

  // uygulama güncellemesi: Releases ve katalog, platforma göre dosya
  const gercek = globalThis.fetch, OZ = 'a'.repeat(64), ad = ['NogAiStudio-Kurulum-2.0.0.exe', 'NogAiStudio-2.0.0-linux-x64.deb', 'NogAiStudio-2.0.0-mac-arm64.dmg']; let kat = null, ozel = false; const giden = [];
  globalThis.fetch = async (u, oz = {}) => { giden.push([String(u), oz.headers?.Authorization]); const j = (x, s = 200) => new Response(JSON.stringify(x), { status: s }); if (/katalog\.json/.test(u)) return kat ? j(kat) : j({}, 404); if (/releases\/latest/.test(u)) return ozel && !oz.headers?.Authorization ? j({}, 404) : j({ tag_name: 'v2.0.0', body: 'not', assets: ad.map((name, i) => ({ name, state: 'uploaded', digest: 'sha256:' + OZ, url: `https://api.github.com/repos/ali/evren/releases/assets/${i}` })) }); return j({}, 404); };
  const site = (platform, ek) => new Site({ ayarlar: { v: { site: 'ali/evren' } }, surum: '1.14.1', platform, ...ek });
  for (const [p, i] of [['win32-x64', 0], ['linux-x64', 1], ['darwin-arm64', 2]]) { const s = site(p); assert.equal(await s.denetle(), 'var', p); assert(s.uygulama.dosya.endsWith('/' + i)); assert(s.adres(s.uygulama.dosya)); }
  let s = site('darwin-x64'); assert.equal(await s.denetle(), 'dosyayok'); assert.equal(s.baskaPlatform, '2.0.0'); assert(giden.every(([, a]) => !a));
  kat = { uygulama: { surum: '2.1.0', dosya: 'https://github.com/ali/evren/releases/download/v2.1.0/k.exe', sha256: OZ, dosyalar: { 'linux-x64': { dosya: 'https://github.com/ali/evren/releases/download/v2.1.0/k.deb', sha256: OZ } } } };
  s = site('linux-x64'); assert.equal(await s.denetle(), 'var'); assert.match(s.uygulama.dosya, /k\.deb$/); s = site('win32-x64'); await s.denetle(); assert.match(s.uygulama.dosya, /k\.exe$/); s = site('darwin-arm64'); await s.denetle(); assert.equal(s.uygulama.surum, '2.0.0');
  kat = null; ozel = true; assert.equal(await site('linux-x64').denetle(), 'yok'); s = site('linux-x64', { depolar: { v: { hesaplar: [{ id: 'h', tur: 'github', adres: 'https://github.com' }] }, anahtar: async () => 'T' } }); giden.length = 0; assert.equal(await s.denetle(), 'var'); assert(giden.filter(([, a]) => a).every(([u]) => u.startsWith('https://api.github.com/')));
  assert.throws(() => s.adres('https://api.github.com/repos/veli/evren/releases/assets/1')); globalThis.fetch = gercek; console.log('sürüm bulma tamam');
  sunucu.closeAllConnections(); sunucu.close(); fs.rmSync(T, { recursive: true, force: true });
})().catch((e) => { console.error(e); process.exit(1); });
