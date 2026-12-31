'use strict';
// Ajan ekranındaki sayfaların (Literatür, Kaynakça, Dosyalar, Proje) eklenti tarafı.
const vscode = require('vscode');
const fs = require('fs');
const path = require('path');
const { projeIncele, eklentiAra } = require('./proje');
const { icindeki } = require('./yol');

const RESIM = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif', '.svg': 'image/svg+xml' };
const METIN = new Set(['.md', '.txt', '.csv', '.tsv', '.bib', '.ris', '.json', '.log', '.yaml', '.yml', '.xml', '.py', '.r', '.js', '.ts', '.tex', '.sql', '.html', '.css']);

/** Klasörde (3 düzey) uygun dosyalar, en yeni başta. */
function bulunan(kok, desen) {
  const out = [], yigin = [[kok, 0]];
  while (yigin.length && out.length < 300) {
    const [d, k] = yigin.pop();
    let l; try { l = fs.readdirSync(d, { withFileTypes: true }); } catch { continue; }
    for (const e of l) {
      const f = path.join(d, e.name);
      if (/^[.~]|^(node_modules|__pycache__|venv)$/.test(e.name)) continue;
      if (e.isDirectory()) { if (k < 2) yigin.push([f, k + 1]); } else if (desen.test(e.name)) try { out.push({ yol: f, ad: path.relative(kok, f), zaman: fs.statSync(f).mtimeMs }); } catch { /* silinmiş */ }
    }
  }
  return out.sort((a, b) => b.zaman - a.zaman).slice(0, 50);
}

async function skillIste(o, id, dosya, fonksiyon, args, sure = 180000) {
  const s = o.skiller.etkinler().find((x) => x.id === id);
  if (!s) throw new Error("Bu sayfanın kullandığı skill kapalı. Ayarlar > Skill'ler bölümünden açın.");
  const eksik = await o.skiller.eksikler(s);
  if (eksik.length) throw new Error(`Eksik Python kütüphanesi: ${eksik.join(', ')}. Ayarlar > Skill'ler > ${s.baslik} bölümünden kurun.`);
  const y = await o.skiller.calistir(s, { ad: fonksiyon, dosya: `scripts/${dosya}`, fonksiyon }, args, { calismaKlasoru: o.kok(), ciktiKlasoru: o.ciktiKlasoru(), sure, sinir: 3e6 });
  if (!y.ok) throw new Error(String(y.hata).replace(/^\w+(Error|Hatasi): /, '').replace(/ \(\w+\.py:\d+\)$/, ''));
  return y;
}
/** Microsoft'un sürücüsü lisansı gereği kurulum dosyasına konmaz; ilk bağlantıda kullanıcı onayıyla PyPI'den iner. */
async function mssqlSurucu(o) {
  const s = o.skiller.etkinler().find((x) => x.id === 'veri-analizi');
  if (!s || fs.existsSync(path.join(o.skiller.kutuphane(s.id), 'mssql_python'))) return true;
  const c = await vscode.window.showInformationMessage('SQL Server sürücüsü indirilsin mi?', { modal: true, detail: "Microsoft'un sürücüsü (yaklaşık 20 MB) Python paket deposundan indirilir. Kurarsanız Microsoft ODBC Driver 18 lisans koşullarını kabul etmiş olursunuz. MySQL ve PostgreSQL için gerekmez." }, 'Kabul et ve kur', 'Lisansı oku');
  if (c === 'Lisansı oku') { await vscode.commands.executeCommand('vscode.open', vscode.Uri.file(path.join(s.klasor, 'lisans', 'MICROSOFT_ODBC_DRIVER_18.txt')), o.duzen.yan); throw new Error('Lisans metni yanda açıldı. Okuduktan sonra yeniden Bağlan düğmesine basın.'); }
  if (c !== 'Kabul et ve kur') return false;
  await vscode.window.withProgress({ location: vscode.ProgressLocation.Notification, title: 'SQL Server sürücüsü kuruluyor' }, () => o.skiller.kutuphaneKur(s, ['mssql-python==1.20.0']));
  return true;
}
const akademik = async (o, fn, args = {}) => (await skillIste(o, 'akademik-arama', 'akademik.py', fn, args)).sonuc;

// Veritabanı sunucuları: parola güvenli kasada durur, ekrana hiç gönderilmez.
const VT = ['veri-analizi', 'VT_BAGLANTILAR'], VT_ALAN = ['tur', 'sunucu', 'port', 'veritabani', 'kullanici', 'windows', 'guven'];
const vtOku = async (o) => { try { return JSON.parse(await o.ayarlar.skillGizli(...VT)) || {}; } catch { return {}; } };
const vtYaz = (o, d) => o.ayarlar.skillGizliYaz(...VT, Object.keys(d).length ? JSON.stringify(d) : '');
const vtAcik = (ad, k) => ({ ad, ...Object.fromEntries(VT_ALAN.map((a) => [a, k[a] ?? ''])), parolaVar: !!k.parola });
const vtBulunan = new Map();
/** Parola boş bırakıldıysa kayıtlı veya projede bulunan bağlantıdan alır; yalnızca sunucu ve kullanıcı aynıysa. */
async function vtBaglanti(o, b, kaynak) {
  const k = Object.fromEntries(VT_ALAN.map((a) => [a, typeof b[a] === 'boolean' ? b[a] : String(b[a] ?? '').trim()]));
  k.parola = String(b.parola || '');
  if (!k.sunucu) throw new Error('Sunucu adresini yazın.');
  if (k.port && !/^\d{1,5}$/.test(k.port)) throw new Error('Kapı (port) bir sayı olmalı.');
  const e = kaynak && (vtBulunan.get(kaynak) || (await vtOku(o))[kaynak]);
  if (!k.parola && !k.windows && e?.parola) {
    if (['tur', 'sunucu', 'kullanici'].some((a) => String(e[a] || '') !== k[a]) || String(e.port || '') !== k.port) throw new Error('Sunucu veya kullanıcı değişti; parolayı yeniden yazın.');
    k.parola = e.parola;
  }
  return k;
}

const PAKET_DOSYASI = /^(requirements[\w.-]*\.txt|pyproject\.toml|package\.json|.*\.csproj)$/i;
/** Paket listesi olan klasörler (kök ve iki düzey altı), köke göre yol. */
function paketProjeleri(kok) {
  const out = [], bak = (d, k) => {
    let l; try { l = fs.readdirSync(d, { withFileTypes: true }); } catch { return; }
    if (l.some((e) => e.isFile() && PAKET_DOSYASI.test(e.name))) out.push(path.relative(kok, d) || '.');
    if (k < 2) for (const e of l) if (e.isDirectory() && !/^\.|^(node_modules|__pycache__|venv|bin|obj|dist|build)$/.test(e.name) && out.length < 50) bak(path.join(d, e.name), k + 1);
  };
  bak(kok, 0);
  return out;
}
function projeKlasoru(o, proje) {
  const kok = o.kok(), y = String(proje || '.');
  if (!paketProjeleri(kok).includes(y)) throw new Error('Bu klasörde paket listesi (requirements.txt, pyproject.toml, package.json veya .csproj) yok.');
  return path.join(kok, y);
}
function paketRaporu(kok) {
  const f = path.join(kok, '.evren', 'paket-raporu.json');
  if (!fs.existsSync(f)) throw new Error('Önce paketleri denetleyin.');
  const r = JSON.parse(fs.readFileSync(f, 'utf8'));
  return { zaman: r.zaman, paketler: r.paketler || [], denetlenemedi: r.denetlenemedi || {}, notlar: r.notlar || [], yedek: fs.existsSync(path.join(kok, '.evren', 'yedek')) };
}

/** UTF-8 değilse Türkçe Windows kodlamasıyla okur (Excel'in kaydettiği CSV'ler). */
function metinOku(f) {
  const b = fs.readFileSync(f);
  try { return new TextDecoder('utf-8', { fatal: true }).decode(b); } catch { return new TextDecoder('windows-1254').decode(b); }
}

function icerde(o, yol) {
  const t = icindeki([o.kok(), o.ciktiKlasoru()], path.resolve(o.kok(), String(yol || '.')));
  if (!t) throw new Error('Bu dosya açık klasörün dışında.');
  return t;
}

const YONTEM = {
  // ---------------------------------------------------------------- literatür ve kaynakça
  async literatur() { return JSON.parse(await akademik(this, 'ekran_basla')); },
  async ara({ sorgu, veritabanlari, yil_bas, yil_son, siralama, acik_erisim, adet }) { return JSON.parse(await akademik(this, 'ekran_ara', { sorgu, veritabanlari, yil_bas, yil_son, siralama, acik_erisim, adet })); },
  async kaynakcaEkle({ kimlik }) { await akademik(this, 'kaynakca_ekle', { kimlikler: [kimlik] }); },
  async kaynakcaCikar({ kimlik }) { await akademik(this, 'kaynakca_cikar', { kimlikler: [kimlik] }); },
  async kaynakca({ stil, dil }) { return JSON.parse(await akademik(this, 'ekran_kaynakca', { stil, dil })); },
  async kaynakcaYaz({ bicim, stil, dil }) { return (await skillIste(this, 'akademik-arama', 'akademik.py', 'kaynakca_yaz', { bicim, stil, dil })).dosyalar?.[0]; },
  /** Klasörün kaynakçasını gerçek kayıtlarla karşılaştırır; kapalı skill çalıştırılmaz. */
  async kaynakDenetle() {
    const s = this.skiller.etkinler().find((x) => x.id === 'akademik-kanit'), a = s?.araclar.find((x) => x.ad === 'kaynak_denetle');
    if (!a) throw new Error("Kaynak denetimi skill'i kapalı. Ayarlar > Skill'ler bölümünden açın.");
    const y = await this.skiller.calistir(s, a, {}, { calismaKlasoru: this.kok(), ciktiKlasoru: this.ciktiKlasoru(), sure: 1800000 });
    if (!y.ok) throw new Error(y.hata);
    return { sonuc: y.sonuc, dosyalar: y.dosyalar || [] };
  },
  async kaynakcaAl() {
    const u = await vscode.window.showOpenDialog({ openLabel: 'Aktar', title: 'Kaynakça dosyası veya makale seçin', filters: { 'Kaynakça veya makale': ['bib', 'ris', 'docx', 'pdf', 'txt'] } });
    return u ? akademik(this, 'kaynakca_ice_aktar', { dosya: u[0].fsPath }) : null;
  },
  async pdfIndir({ kimlik }) { const y = await skillIste(this, 'akademik-arama', 'akademik.py', 'makale_indir', { kimlik }); return y.dosyalar?.[0]; },
  // ---------------------------------------------------------------- veri analizi ve makale
  veriDosyalari() { return bulunan(this.kok(), /\.(csv|tsv|xlsx?|xlsm|sav|zsav|dta|sas7bdat|sqlite3?|db)$/i); },
  makaleler() { return bulunan(this.kok(), /\.docx$/i); },
  async dosyaSec({ tur }) {
    const u = await vscode.window.showOpenDialog({ openLabel: 'Aç', defaultUri: vscode.Uri.file(this.kok()), filters: tur === 'makale' ? { 'Word belgesi': ['docx'] } : { Veri: ['csv', 'tsv', 'txt', 'xlsx', 'xls', 'xlsm', 'sav', 'zsav', 'dta', 'sas7bdat', 'sqlite', 'sqlite3', 'db', 'docx', 'doc'] } });
    return u?.[0].fsPath || null;
  },
  async veriSec() {
    const u = await vscode.window.showOpenDialog({ canSelectMany: true, openLabel: 'Ekle', defaultUri: vscode.Uri.file(this.kok()), filters: { Veri: ['csv', 'tsv', 'txt', 'xlsx', 'xls', 'xlsm', 'sav', 'zsav', 'dta', 'sas7bdat', 'sqlite', 'sqlite3', 'db', 'docx', 'doc'] } });
    return (u || []).map((x) => x.fsPath);
  },
  /** Seçilen dosyaları birlikte inceler: tablolar, aralarındaki bağlantılar, kayıtlı konu. */
  async veriTani({ kaynaklar }) { return JSON.parse((await skillIste(this, 'veri-analizi', 'baglanti.py', 'ekran_tani', { kaynaklar }, 1800000)).sonuc); },
  async vtListe() { return Object.entries(await vtOku(this)).map(([ad, k]) => vtAcik(ad, k)); },
  /** appsettings.json, web.config ve .env içindeki bağlantılar. */
  async vtBul() {
    const l = JSON.parse((await skillIste(this, 'veri-analizi', 'sunucu.py', 'ekran_vt_bul', {})).sonuc);
    vtBulunan.clear();
    return l.map((k, i) => { vtBulunan.set(`#${i}`, k); return { ...vtAcik(k.ad, k), kaynak: `#${i}`, dosya: k.dosya }; });
  },
  async vtDene({ baglanti, kaynak }) {
    if (baglanti?.tur === 'mssql' && !await mssqlSurucu(this)) throw new Error('SQL Server sürücüsü kurulmadan bağlanılamaz.');
    return JSON.parse((await skillIste(this, 'veri-analizi', 'sunucu.py', 'ekran_vt_dene', { baglanti: await vtBaglanti(this, baglanti, kaynak) })).sonuc);
  },
  async vtKaydet({ ad, baglanti, kaynak }) {
    const k = await vtBaglanti(this, baglanti, kaynak), d = await vtOku(this);
    if (!k.veritabani) throw new Error('Veritabanını seçin.');
    const temel = String(ad || k.veritabani).replace(/[\r\n,:]+/g, ' ').trim().slice(0, 60) || 'Sunucu';
    const ayni = Object.keys(d).find((x) => x === kaynak || VT_ALAN.slice(0, 5).every((a) => String(d[x][a] ?? '') === String(k[a])));
    if (ayni) delete d[ayni];
    let yeni = temel;
    for (let i = 2; Object.keys(d).some((x) => x.toLowerCase() === yeni.toLowerCase()); i++) yeni = `${temel} ${i}`;
    d[yeni] = k;
    await vtYaz(this, d);
    return yeni;
  },
  async vtSil({ ad }) { const d = await vtOku(this); delete d[ad]; await vtYaz(this, d); },
  async veriBaglam({ kaynaklar, konu, soru, reddedilen }) { await skillIste(this, 'veri-analizi', 'baglanti.py', 'ekran_baglam', { kaynaklar, konu, soru, reddedilen }); },
  async veriBirlestir({ kaynaklar }) { const y = await skillIste(this, 'veri-analizi', 'baglanti.py', 'veri_birlestir', { kaynaklar }, 1800000); return { metin: y.sonuc, dosya: y.dosyalar?.[0] || '' }; },
  async veri({ dosya, tablo }) { return JSON.parse((await skillIste(this, 'veri-analizi', 'istatistik.py', 'ekran_veri', { dosya, tablo })).sonuc); },
  async veriIsle({ is, args }) {
    const d = { istatistik: 'istatistik.py', grafik_ciz: 'grafik.py', makine_ogrenmesi: 'ogrenme.py', kumeleme: 'ogrenme.py', boyut_indirgeme: 'ogrenme.py' }[is];
    if (!d) throw new Error('Bilinmeyen işlem.');
    const y = await skillIste(this, 'veri-analizi', d, is, args, 1800000);
    return { metin: y.sonuc, dosyalar: y.dosyalar || [], gorsel: (y.dosyalar || []).filter((f) => /\.(png|svg)$/i.test(f)).slice(0, 1).map((f) => YONTEM.onizle.call(this, { yol: f }))[0] || null };
  },
  async makale({ dosya }) { return JSON.parse((await skillIste(this, 'makale-duzenle', 'makale.py', 'ekran_makale', { dosya })).sonuc); },
  async makaleIsle({ is, args }) {
    if (!['makale_denetle', 'degisiklikleri_sonuclandir'].includes(is)) throw new Error('Bilinmeyen işlem.');
    const y = await skillIste(this, 'makale-duzenle', 'makale.py', is, args);
    return { metin: y.sonuc, dosyalar: y.dosyalar || [] };
  },
  // ---------------------------------------------------------------- dosyalar
  dosyalar({ yol = '' }) {
    const d = icerde(this, yol);
    const l = fs.readdirSync(d, { withFileTypes: true }).filter((e) => !/^\.|^(node_modules|__pycache__)$/.test(e.name)).slice(0, 1000).map((e) => {
      const s = e.isFile() ? fs.statSync(path.join(d, e.name)) : null;
      return { ad: e.name, yol: path.join(d, e.name), klasor: e.isDirectory(), boyut: s?.size, zaman: s?.mtimeMs };
    }).sort((a, b) => b.klasor - a.klasor || a.ad.localeCompare(b.ad, 'tr'));
    return { yol: path.relative(this.kok(), d), kok: this.kok(), dosyalar: l };
  },
  onizle({ yol }) {
    const f = icerde(this, yol), u = path.extname(f).toLowerCase(), ad = path.basename(f);
    if (!fs.existsSync(f)) throw new Error('Dosya artık burada değil.');
    const boy = fs.statSync(f).size;
    if (RESIM[u] && boy < 2e7) return { ad, yol: f, tur: 'gorsel', veri: `data:${RESIM[u]};base64,${fs.readFileSync(f).toString('base64')}` };
    if (METIN.has(u) && boy < 2e6) return { ad, yol: f, tur: u === '.md' ? 'md' : u === '.csv' || u === '.tsv' ? 'tablo' : 'metin', veri: metinOku(f) };
    return null;
  },
  guven() { return vscode.commands.executeCommand('workbench.trust.manage'); },
  guncelle() { return this.guncelle(); },
  klasorSec() { return vscode.commands.executeCommand('workbench.action.files.openFolder'); },
  // ---------------------------------------------------------------- proje ve eklentiler
  proje() { return projeIncele({ kok: this.kok(), python: this.python, eklentiVar: (id) => !!vscode.extensions.getExtension(id) }); },
  paketProjeleri() { return paketProjeleri(this.kok()); },
  async paketTara({ proje }) {
    const kok = projeKlasoru(this, proje);
    await skillIste(this, 'site-kur', 'paket.py', 'paket_tara', { proje: path.relative(this.kok(), kok) || '.', bicim: 'json' }, 600000);
    return paketRaporu(kok);
  },
  /** Sürümler ekrandan değil rapordan alınır; onay penceresi güncellenecek her paketi gösterir. */
  async paketGuncelle({ proje, paketler }) {
    if (this.sohbet.kesici) throw new Error('Ajan çalışıyor. Bitmesini bekleyin veya durdurun.');
    if (!vscode.workspace.isTrusted) throw new Error('Önce bu klasöre güvenin.');
    const kok = projeKlasoru(this, proje), ist = new Set((paketler || []).map(String));
    const l = paketRaporu(kok).paketler.filter((p) => p.oneri && ist.has(`${p.eko}:${p.ad}:${p.surum}`)).map((p) => ({ ekosistem: p.eko, ad: p.ad, eski: p.surum, yeni: p.oneri, buyuk_surum: !!p.buyuk }));
    if (!l.length) throw new Error('Güncellenecek paket seçin.');
    const buyuk = l.some((x) => x.buyuk_surum), detail = `${l.map((x) => `${x.ad}: ${x.eski} → ${x.yeni}${x.buyuk_surum ? '  (ana sürüm değişiyor)' : ''}`).join('\n')}\n\n${buyuk ? 'Ana sürüm değişen paketlerde kodunuzun uyarlanması gerekebilir. ' : ''}Önce yedek alınır, sorun çıkarsa eski haline dönülür.`;
    if (await vscode.window.showWarningMessage(`${l.length} paket güncellensin mi?`, { modal: true, detail }, 'Güncelle') !== 'Güncelle') return null;
    return (await skillIste(this, 'site-kur', 'paket.py', 'paket_guncelle', { proje: path.relative(this.kok(), kok) || '.', paketler: l }, 1800000)).sonuc.replace(/\n?Geri almak için: paket_geri_al.*/, '');
  },
  async paketGeriAl({ proje }) {
    if (this.sohbet.kesici) throw new Error('Ajan çalışıyor. Bitmesini bekleyin veya durdurun.');
    const kok = projeKlasoru(this, proje);
    if (await vscode.window.showWarningMessage('Son paket güncellemesi geri alınsın mı?', { modal: true, detail: 'Paket dosyaları ve kurulu sürümler güncellemeden önceki haline döner.' }, 'Geri al') !== 'Geri al') return null;
    return (await skillIste(this, 'site-kur', 'paket.py', 'paket_geri_al', { proje: path.relative(this.kok(), kok) || '.' }, 1800000)).sonuc;
  },
  eklentiKur({ kimlik }) { return this.eklentiKur(kimlik); },
  // ---------------------------------------------------------------- düzen
  calisma({ deger }) { this.ayarlar.kaydet({ calisma: deger === 'kod' ? 'kod' : 'akademik' }); },
  terminal() { return this.duzen.terminal(); },
  async eklentiAra({ sorgu }) { return (await eklentiAra(String(sorgu || '').slice(0, 100))).map((e) => ({ ...e, kurulu: !!vscode.extensions.getExtension(e.kimlik) })); },
  duzenleyicideAc({ yol }) { return vscode.commands.executeCommand('vscode.open', vscode.Uri.file(icerde(this, yol)), this.duzen.yan); },
};

module.exports = { YONTEM };
