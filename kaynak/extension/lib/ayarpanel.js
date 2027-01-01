'use strict';
// NogAi Ayarları sayfası: model ve API, skill'ler, belgeler, ajan.
const vscode = require('vscode');
const fs = require('fs');
const path = require('path');
const debug = require('./debug');
const { sayfa } = require('./web');
const { yeniMi, VARSAYILAN_KAYNAK } = require('./site');
const llm = require('./llm');
const { WIN } = require('./python');
const yerel = require('./yerel');
const yonlendir = require('./yonlendir');
const modeller = require('./modeller');
const ekip = require('./ekip');

class AyarPaneli {
  constructor(o) { this.o = o; this.bekleyen = null; this.kesici = new Map(); }

  goster(bolum = 'model', ek = {}) {
    this.bekleyen = { bolum, ...ek };
    if (this.p) { this.p.reveal(); if (this.acildi) this.yolla(); return; }
    this.p = vscode.window.createWebviewPanel('evren.ayarlar', 'NogAi Ayarları', vscode.ViewColumn.One,
      { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [vscode.Uri.joinPath(this.o.context.extensionUri, 'media')] });
    this.p.iconPath = vscode.Uri.joinPath(this.o.context.extensionUri, 'media', 'logo.svg');
    this.p.webview.html = sayfa(this.p.webview, this.o.context.extensionUri, 'ayarlar', '', ['gorselmodel', 'depo', 'masaustu', 'antigravity', 'telefon']);
    this.p.onDidDispose(() => { this.p = null; this.acildi = false; this.bekleyen = null; });
    this.p.webview.onDidReceiveMessage(async (m) => {
      if (m.t === 'baglanti' && /^https:\/\//.test(m.adres)) return vscode.env.openExternal(vscode.Uri.parse(m.adres));
      if (m.t !== 'cagir' || !Object.hasOwn(YONTEM, m.ad)) return;
      const p = this.p;
      try { p?.webview.postMessage({ t: 'yanit', no: m.no, sonuc: await YONTEM[m.ad].call(this, m.veri || {}) }); } catch (e) { p?.webview.postMessage({ t: 'yanit', no: m.no, hata: e.message }); }
    });
  }

  cagir(ad, veri = {}) { return YONTEM[ad].call(this, veri); }
  yerSec(yer) { return YONTEM.yerSec.call(this, { yer }); }
  yolla() { if (this.bekleyen) this.p?.webview.postMessage({ t: 'git', ...this.bekleyen }); this.bekleyen = null; }
  tazele() { if (this.acildi) this.durum().then((d) => this.p?.webview.postMessage({ t: 'durum', durum: d })); }
  ilerleme(konu, metin) { this.p?.webview.postMessage({ t: 'ilerleme', konu, metin }); }

  /** Kullanıcının eklediği ve özel modeller: her yerde "sağlayıcı::model" olarak seçilir. */
  async eklenenler() {
    const a = this.o.ayarlar, out = [];
    for (const m of a.v.ozelModeller) { const t = a.tanim(m.saglayici); if (t) out.push({ deger: `${m.saglayici}::ozel/${m.ad}`, saglayici: m.saglayici, saglayiciAd: t.ad, model: m.model, ozel: m.ad, yonerge: m.yonerge, sicaklik: m.sicaklik, tur: 'sohbet', gorsel: a.gorselMi(m.saglayici, m.model), hazir: await a.kullanilir(m.saglayici) }); }
    for (const [sid, l] of Object.entries(a.v.ekModeller)) { const t = a.tanim(sid); if (t) for (const m of l) { const x = yonlendir.tanimla(m); out.push({ deger: `${sid}::${m.id}`, saglayici: sid, saglayiciAd: t.ad, model: m.id, tur: x.tur, gorsel: x.gorsel, hazir: await a.kullanilir(sid) }); } }
    return out;
  }

  async durum() {
    const a = this.o.ayarlar, eklenen = await this.eklenenler();
    const saglayicilar = await Promise.all(a.idler().map(async (id) => ({ ...a.saglayici(id), burada: id === 'ollama' || a.yerelMi(id, ''), bulut: id === 'ollama' && modeller.bulutMu(a.saglayici(id).model), anahtarVar: !!(await a.anahtar(id)) })));
    const kaynak = await a.ekipKaynagi();
    return {
      eklenen, ekip: { ...a.v.ekip, isler: Object.entries(ekip.UZMAN_AD).map(([id, ad]) => ({ id, ad })), kaynak: kaynak ? a.tanim(kaynak.id).ad : '', modellerListe: kaynak ? kaynak.katalog.map(yonlendir.tanimla).filter((m) => m.tur === 'sohbet').map((m) => ({ deger: `${kaynak.id}::${m.id}`, ad: m.id })) : [], oto: kaynak ? yonlendir.sirali('genel', kaynak.katalog) : [] },
      yer: a.yerelde ? 'yerel' : 'api', yerelDisari: a.v.yerelDisari, yerelBaglam: a.v.yerelBaglam, saglayici: a.v.saglayici, saglayicilar, sicaklik: a.v.sicaklik, enCokAdim: a.v.enCokAdim, onayKipi: a.v.onayKipi, ciktiKlasoru: a.v.ciktiKlasoru, python: a.v.python, debug: a.v.debug, site: a.v.site, siteVarsayilan: VARSAYILAN_KAYNAK, rag: a.v.rag, gunlukSinir: a.v.gunlukSinir, bugun: a.gunler[a.gun()] || {},
      yardimci: { ...a.v.yardimci, etkin: (await a.yardimciSaglayici()) || '', gorevler: await Promise.all(['metin', 'gorsel', 'ocr', 'ses', 'konusma'].map(async (g) => ({ id: g, ad: yonlendir.GOREV[g].ad, secilen: (await a.gorevBaglanti(g))?.model || '', liste: a.katalog(a.v.yardimci.saglayici).map(yonlendir.tanimla).filter((m) => (g === 'gorsel' ? m.gorsel : m.tur === yonlendir.GOREV[g].tur)).map((m) => m.id) }))) },
      skiller: this.o.skiller.liste.map((s) => ({ id: s.id, baslik: s.baslik, aciklama: s.aciklama, simge: s.simge, surum: s.surum, yazar: s.yazar, hazir: s.hazir, asil: s.asil || '', etkin: s.etkin, hata: s.hata, istegeBagli: s.istegeBagli, kurulum: s.kurulum })),
      yenilik: { yeni: this.o.site.yenilik.yeni.length, guncelle: this.o.site.yenilik.guncelle.length },
      depo: require('./depopanel').ozet(this.o),
      telefon: this.o.telefon?.durumBilgisi() || { esli: false, bagli: false },
      tema: ((c) => (c.get('window.autoDetectColorScheme') ? 'sistem' : ({ 'Evren Koyu': 'koyu', 'Evren Açık': 'acik' })[c.get('workbench.colorTheme')] || 'baska'))(vscode.workspace.getConfiguration()), surum: this.o.context.extension.packageJSON.version,
    };
  }

  // ---------------------------------------------------------------- skill akışları
  async donustur(yollar) {
    if (!yollar.length) throw new Error('Dönüştürülecek bir .py dosyası seçin.');
    this.goster('skiller', { taslak: await this.o.skiller.incele(yollar) });
  }

  async iceAktar(kaynak) {
    const r = await this.o.skiller.getir(kaynak);
    try {
      if (r.skiller.length) {
        let sec = r.skiller;
        if (sec.length > 1) {
          sec = (await vscode.window.showQuickPick(sec.map((s) => ({ label: s.id, detail: s.aciklama, s })), { canPickMany: true, ignoreFocusOut: true, placeHolder: `${sec.length} skill bulundu. Kurulacakları seçin.` }) || []).map((x) => x.s);
          if (!sec.length) return null;
        }
        const kurulan = [];
        for (const s of sec) {
          const eski = this.o.skiller.liste.find((x) => x.id === s.id && !x.hazir);
          const secim = eski && await vscode.window.showInformationMessage(`'${eski.baslik}' zaten kurulu.`, { modal: true, detail: 'Güncellerseniz dosyaları yenisiyle değişir, girdiğiniz ayarlar kalır.' }, 'Güncelle', 'Ayrı kur');
          if (eski && !secim) continue;
          kurulan.push(this.o.skiller.kur(s, /^https?:/.test(kaynak) ? kaynak : path.basename(kaynak), secim === 'Güncelle'));
        }
        if (!kurulan.length) return null;
        this.goster('skiller', { skill: kurulan[0].id });
        return kurulan.map((s) => s.id);
      }
      if (r.py.length) { await this.donustur(r.py); return []; }
      throw new Error('İçinde SKILL.md veya .py dosyası bulunamadı.');
    } finally { fs.rmSync(r.gecici, { recursive: true, force: true }); }
  }

  async paketle(id) {
    const s = this.o.skiller.bul(id);
    const d = await this.o.skiller.denetle(s.klasor);
    if (d.gizli.length) {
      const e = await vscode.window.showWarningMessage('Bu skill içinde anahtar veya şifreye benzeyen metin var.', { modal: true, detail: `Paylaşırsanız alan herkes görür:\n${d.gizli.slice(0, 12).join('\n')}` }, 'Yine de paketle');
      if (!e) return null;
    }
    const u = await vscode.window.showSaveDialog({ defaultUri: vscode.Uri.file(path.join(this.o.kok(), `${s.id}-${(s.surum || '1.0.0').replace(/[^\w.-]/g, '')}.evrenskill`)), filters: { 'NogAi skill paketi': ['evrenskill'] }, saveLabel: 'Paketle' });
    if (!u) return null;
    const r = await this.o.skiller.paketle(s, u.fsPath);
    vscode.window.showInformationMessage(`${s.baslik} paketlendi. Bu dosyayı paylaşabilirsiniz.`, 'Klasörde göster').then((x) => x && vscode.commands.executeCommand('revealFileInOS', u));
    return r.yol;
  }
}

/** Web sayfasının çağırabildiği yöntemler. */
const BAGLAM = [12288, 16384, 32768, 65536];
/** Kısa bir istekle yanıt ve araç kullanımı denenir. */
async function aracDene(b) {
  const t = Date.now(), sinyal = AbortSignal.timeout(b.baglam ? 600000 : 180000), soru = [{ role: 'user', content: 'Saati öğrenmek için saat_kac aracını çağır.' }], sn = () => `${((Date.now() - t) / 1000).toFixed(1)} sn`;
  try {
    const m = await llm.akis(b, { mesajlar: soru, araclar: [{ type: 'function', function: { name: 'saat_kac', description: 'Saati verir.', parameters: { type: 'object', properties: {} } } }], sicaklik: 0, sinyal }, () => {});
    if (m.tool_calls) return `Yanıt verdi ve araç kullanabiliyor (${sn()}). Ana model olarak kullanılabilir.`;
    return `Yanıt verdi ama araç çağırmadı (${sn()}). Ana model yerine özet ve çeviri gibi ek işlerde kullanın.`;
  } catch (e) {
    if (e.durum !== 400 && e.durum !== 422) throw e;
    await llm.sor(b, [{ role: 'user', content: 'Yalnızca "hazır" yaz.' }], { sinyal });
    return `Yanıt verdi ama araç desteği yok (${sn()}). Ana model yerine özet ve çeviri gibi ek işlerde kullanın.`;
  }
}
const gb1 = (b) => (b / 1e9).toFixed(1).replace('.', ',');
const YONTEM = {
  async guncellemeDenetle() {
    const d = await this.o.site.denetle(); this.o.sohbet.durumGonder();
    if (d === 'var') { await this.o.guncelle(); return `${this.o.site.uygulama?.surum} sürümü var.`; }
    if (d === 'dosyayok') return `${this.o.site.baskaPlatform} sürümü yayımlanmış ama bu işletim sistemi için kurulum dosyası eklenmemiş.`;
    return d === 'guncel' ? 'En yeni sürümü kullanıyorsunuz.' : this.o.site.kaynak() ? 'Bu kaynakta yayımlanmış sürüm yok. Uygulama normal çalışmaya devam eder.' : 'Güncelleme kaynağı henüz ayarlanmadı.';
  },
  geri() { this.p?.dispose(); this.o.sohbet.yoneticiAc(); },
  async basla() { this.acildi = true; setTimeout(() => this.yolla(), 0); return this.durum(); },

  // API / bu bilgisayar
  /** Hazır bir seçim varsa hemen geçer (true); yoksa kullanıcı önce sayfadaki adımları tamamlar (false). */
  async yerSec({ yer }) {
    const a = this.o.ayarlar, burada = a.yerelde;
    if ((yer === 'yerel') === burada) return true;
    if (yer === 'yerel') {
      const aday = [...new Set([a.v.sonYerel, 'ollama'])].find((id) => id && a.tanim(id) && a.yerelMi(id) && a.saglayici(id).model);
      if (!aday) return false;
      a.kaydet({ sonApi: a.v.saglayici, sonYerel: aday, saglayici: aday });
      return true;
    }
    const s = a.tanim(a.v.sonApi) && !a.tanim(a.v.sonApi).kaldirildi && !a.yerelMi(a.v.sonApi) ? a.v.sonApi : 'evren';
    a.kaydet({ sonYerel: a.v.saglayici, sonApi: s, saglayici: s });
    return a.hazirMi();
  },
  yerelYaz(v) {
    const y = {};
    if (v.disari !== undefined) y.yerelDisari = !!v.disari;
    if (BAGLAM.includes(Number(v.baglam))) y.yerelBaglam = Number(v.baglam);
    this.o.ayarlar.kaydet(y);
  },
  /** Seçili ana modeli kısa bir araç çağrısıyla dener; Ollama'da nerede çalıştığını da söyler. */
  async yerelDene() {
    const a = this.o.ayarlar, b = await a.baglanti();
    if (!b.model) throw new Error('Önce bir model seçin.');
    const r = await aracDene(b), yuzde = a.v.saglayici === 'ollama' ? await modeller.nerede(b.base_url, b.model).catch(() => null) : null;
    return `${r}${yuzde === null ? '' : yuzde >= 99 ? ' Model tümüyle ekran kartında çalışıyor.' : yuzde <= 1 ? ' Model işlemcide çalışıyor; yanıtlar yavaş olur.' : ` Modelin %${yuzde} kadarı ekran kartında; daha küçük model veya daha kısa bağlam hızlandırır.`}`;
  },
  /** LM Studio, llama.cpp gibi OpenAI uyumlu yerel sunucu. Sunucu yanıt verirse eklenir. */
  async yerelSunucu({ ad, baseUrl }) {
    const a = this.o.ayarlar;
    ad = String(ad || '').trim().slice(0, 40); baseUrl = String(baseUrl || '').trim().replace(/\/+$/, '');
    if (!ad) throw new Error('Bir ad yazın.');
    if (!/^http:\/\/(localhost|127(\.\d+){3}|\[::1\])(:\d+)?(\/\S*)?$/.test(baseUrl)) throw new Error('Bu bilgisayarın adresini yazın, ör. http://localhost:1234/v1');
    const l = (await llm.modeller({ base_url: baseUrl, api_key: '' })), s = l.map(yonlendir.tanimla).filter((m) => m.tur === 'sohbet').map((m) => m.id);
    if (!s.length) throw new Error('Sunucu çalışıyor ama yüklü sohbet modeli yok. Programda bir model yükleyin.');
    const eski = Object.entries(a.v.ekSaglayicilar).find(([, x]) => x.baseUrl === baseUrl)?.[0], onceki = a.v.saglayici, burada = a.yerelde, id = eski || a.saglayiciEkle(ad, baseUrl);
    a.saglayiciKaydet(id, { modeller: s, katalog: l, model: s[0], gorsel: a.gorselMi(id, s[0]) });
    a.kaydet({ saglayici: id, sonYerel: id, yerelBaglam: 16384, ...(burada ? {} : { sonApi: onceki }) });
    return `${s.length} model bulundu, ${s[0]} seçildi. Programda modeli en az 16384 token bağlamla yükleyin.`;
  },
  kilavuz() { return fs.promises.readFile(path.join(this.o.context.extensionPath, 'KILAVUZ.md'), 'utf8'); },
  guncelleme() { return fs.promises.readFile(path.join(this.o.context.extensionPath, 'GUNCELLEME.md'), 'utf8'); },

  // model ve API
  saglayiciSec({ id }) { if (this.o.ayarlar.tanim(id)) this.o.ayarlar.kaydet({ saglayici: id }); },
  saglayiciEkle({ ad, baseUrl }) {
    ad = String(ad || '').trim().slice(0, 40); baseUrl = String(baseUrl || '').trim().replace(/\/+$/, '');
    if (!ad) throw new Error('Bir ad yazın.');
    if (!/^https?:\/\/[^\s]+$/.test(baseUrl)) throw new Error('Adres http:// veya https:// ile başlamalı.');
    this.o.ayarlar.saglayiciEkle(ad, baseUrl);
  },
  async saglayiciSil({ id }) {
    const t = this.o.ayarlar.tanim(id);
    if (!t?.ek || await vscode.window.showWarningMessage(`${t.ad} ve kayıtlı anahtarı silinsin mi?`, { modal: true }, 'Sil') !== 'Sil') return;
    return this.o.ayarlar.saglayiciSil(id);
  },
  debugIndir() { return this.o.sohbet.debugIndir(debug.hepsi(this.o.depo)); },
  async debugSil() { if (await vscode.window.showWarningMessage('Kayıtlı bütün çalışma raporları silinsin mi?', { modal: true }, 'Sil') !== 'Sil') return; debug.sil(this.o.depo); return 'Raporlar silindi.'; },
  async yerelDurum({ id, tazele }) { return yerel.PROGRAM[id] ? yerel.durum(id, this.o.ayarlar.saglayici(id).program, tazele) : null; },
  async yerelSec({ id }) {
    if (!yerel.PROGRAM[id]) return;
    const u = (await vscode.window.showOpenDialog({ openLabel: 'Seç', title: 'Program dosyası', filters: WIN ? { Program: ['exe', 'cmd'] } : undefined }))?.[0];
    if (u) this.o.ayarlar.saglayiciKaydet(id, { program: u.fsPath });
  },
  /** Giriş, programın kendi ekranında yapılır; NogAi Studio giriş bilgisini görmez. */
  async yerelGiris({ id }) {
    const d = await yerel.durum(id, this.o.ayarlar.saglayici(id).program);
    if (!d.kurulu) throw new Error('Önce programı kurun.');
    const t = vscode.window.createTerminal({ name: 'Giriş', shellPath: WIN ? 'cmd.exe' : undefined, env: { ELECTRON_RUN_AS_NODE: null } });
    t.show(); t.sendText(`"${d.program}" ${d.giris.split(' ').slice(1).join(' ')}`.trim());
    return 'Açılan terminalde girişi tamamlayın, sonra durumu yenileyin.';
  },
  adresAc({ adres }) { if (Object.values(yerel.PROGRAM).some((p) => p.adres === adres)) return vscode.env.openExternal(vscode.Uri.parse(adres)); },
  // modeller
  async hfAra(v) { return modeller.ara({ sorgu: String(v.sorgu || ''), tur: String(v.tur || ''), gguf: !!v.gguf }); },
  hfDosyalar({ id }) { return modeller.dosyalar(String(id)); },
  hfModelEkle({ id, tur, yol }) {
    id = String(id || '').trim(); const t = modeller.TUR[tur] || modeller.TUR.sohbet;
    if (!modeller.KIMLIK.test(id)) throw new Error('Model adını kullanici/model biçiminde yazın.');
    this.o.ayarlar.modelEkle('huggingface', { id: id + (['fastest', 'cheapest'].includes(yol) ? ':' + yol : ''), task: t.task, ...(t.modalities ? { modalities: t.modalities } : {}) });
  },
  async modelCikar({ deger }) {
    const x = (await this.eklenenler()).find((m) => m.deger === deger);
    if (!x) return;
    if (x.ozel) return this.o.ayarlar.ozelSil(x.ozel);
    return this.o.ayarlar.modelCikar(x.saglayici, x.model);
  },
  /** Eklenen modeli ana model yapar. */
  async modelKullan({ deger }) {
    const x = (await this.eklenenler()).find((m) => m.deger === deger), a = this.o.ayarlar;
    if (!x || x.tur !== 'sohbet') throw new Error('Bu model sohbet modeli değil; Ek işler bölümünden seçin.');
    if (!x.hazir) throw new Error(`Önce ${x.saglayiciAd} anahtarınızı girin.`);
    a.saglayiciKaydet(x.saglayici, { model: x.deger.slice(x.saglayici.length + 2), gorsel: x.gorsel });
    a.kaydet({ saglayici: x.saglayici });
    return 'Ana model olarak seçildi.';
  },
  /** Kısa bir istekle yanıt ve araç kullanımı denenir. */
  async modelDene({ deger }) {
    const x = (await this.eklenenler()).find((m) => m.deger === deger), b = await this.o.ayarlar.secilen(deger);
    if (!b) throw new Error('Önce bu sağlayıcının anahtarını girin.');
    if (x?.tur !== 'sohbet') return 'Ses modelleri buradan denenmez. Ek işlerde seçip bir ses kaydıyla deneyin.';
    return aracDene(b);
  },
  async ozelYaz({ ad, saglayici, model, yonerge, sicaklik, baglam }) {
    const a = this.o.ayarlar;
    ad = String(ad || '').trim(); model = String(model || '').trim(); yonerge = String(yonerge || '').trim();
    if (!/^[\p{L}\p{N}][\p{L}\p{N} ._-]{0,39}$/u.test(ad)) throw new Error('Ad en çok 40 karakter olmalı; harf, rakam, boşluk, nokta ve tire kullanın.');
    if (a.v.ozelModeller.some((m) => m.ad === ad)) throw new Error('Bu adda bir model var. Başka bir ad yazın.');
    if (!a.tanim(saglayici) || a.tanim(saglayici).yerel || !model || model.startsWith('ozel/')) throw new Error('Temel modeli seçin.');
    if (yonerge.length > 8000) throw new Error('Yönerge en çok 8000 karakter olabilir.');
    const s = sicaklik === '' || sicaklik === undefined || sicaklik === null ? null : Math.min(2, Math.max(0, Number(sicaklik) || 0)), n = Math.round(Number(baglam)) || 0;
    if (saglayici === 'ollama' && n) {
      if (n < 2048 || n > 262144) throw new Error('Bağlam uzunluğu 2048 ile 262144 arasında olmalı.');
      const yeni = `evren-${require('crypto').createHash('sha1').update(ad).digest('hex').slice(0, 10)}`;
      await modeller.turet(a.saglayici('ollama').baseUrl, yeni, model, n);
      model = yeni;
      await YONTEM.ollamaTazele.call(this).catch(() => {});
    }
    a.ozelYaz({ ad, saglayici, model, yonerge, sicaklik: s });
    return `${ad} eklendi.`;
  },
  /** Ajan için hazırlanmış kopyalar asıl modelin satırında gösterilir. */
  async ollamaDurum() {
    const d = await YONTEM.ollamaTazele.call(this), bellek = require('os').totalmem(), kopya = new Set();
    const l = d.l.filter((m) => !modeller.HAZIR.test(m.ad)).map((m) => { const h = d.l.filter((x) => modeller.HAZIR.test(x.ad) && modeller.hazirAd(m.ad, x.baglam) === x.ad); for (const x of h) kopya.add(x.ad); return { ...m, hazir: h.map((x) => ({ ad: x.ad, baglam: x.baglam })) }; });
    const s = this.o.ayarlar.saglayici('ollama');
    return { calisiyor: d.calisiyor, bellek, l: [...l, ...d.l.filter((m) => modeller.HAZIR.test(m.ad) && !kopya.has(m.ad)).map((m) => ({ ...m, hazir: [{ ad: m.ad, baglam: m.baglam }] }))], secili: s.model, oneri: modeller.ONERI.map((x) => ({ ...x, uygun: bellek >= x.bellek * 0.93e9 })) };
  },
  ollamaSayfasi() { return vscode.env.openExternal(vscode.Uri.parse('https://ollama.com/download')); },
  hfSayfasi({ id }) { return vscode.env.openExternal(vscode.Uri.parse(id === 'anahtar' ? 'https://huggingface.co/settings/tokens/new?ownUserPermissions=inference.serverless.write&tokenType=fineGrained' : modeller.KIMLIK.test(id) ? `https://huggingface.co/${id}` : 'https://huggingface.co/models')); },
  async ollamaTazele() {
    const a = this.o.ayarlar, u = a.saglayici('ollama').baseUrl, d = await modeller.yereller(u);
    d.l = await Promise.all(d.l.map(async (m) => ({ ...m, bulut: modeller.bulutMu(m.ad), ...(await modeller.bilgi(u, m.ad).catch(() => ({}))) })));
    const l = d.l.map((m) => ({ id: m.ad, ...(m.gomme ? { task: 'embedding' } : {}), ...(m.gorsel ? { modalities: ['text', 'image'] } : {}), baglam: m.baglam || 4096 }));
    if (d.calisiyor && JSON.stringify(a.v.saglayicilar.ollama?.katalog) !== JSON.stringify(l)) { a.saglayiciKaydet('ollama', { katalog: l, modeller: l.map(yonlendir.tanimla).filter((m) => m.tur === 'sohbet').map((m) => m.id) }); a.secimleriOnar('ollama'); }
    return d;
  },
  async ollamaIndir({ ad, boyut }) {
    ad = String(ad || '').trim();
    const gb = Number(boyut) > 0 ? `${gb1(boyut)} GB indirilecek. ` : '', bellek = require('os').totalmem();
    if (await vscode.window.showWarningMessage(`${ad} indirilsin mi?`, { modal: true, detail: `${gb}${Number(boyut) > bellek * 0.75 ? 'Bu model bilgisayarınızın belleğine göre büyük; çok yavaş çalışabilir veya açılmayabilir. ' : ''}Model bilgisayarınızda çalışır, istekleriniz internete gitmez.` }, 'İndir') !== 'İndir') return null;
    this.kesici.get('model')?.abort();
    const k = new AbortController(); this.kesici.set('model', k);
    let son = 0;
    try {
      await modeller.indir(this.o.ayarlar.saglayici('ollama').baseUrl, ad, (j) => { if (Date.now() - son < 300 && j.status !== 'success') return; son = Date.now(); this.ilerleme('model', j.total ? `İndiriliyor: %${Math.floor(((j.completed || 0) / j.total) * 100)} (${gb1(j.completed || 0)} / ${gb1(j.total)} GB)` : 'Hazırlanıyor…'); }, k.signal);
    } finally { if (this.kesici.get('model') === k) this.kesici.delete('model'); }
    await YONTEM.ollamaTazele.call(this);
    return `${ad} indirildi.`;
  },
  async ollamaSil({ ad }) {
    if (await vscode.window.showWarningMessage(`${ad} bilgisayarınızdan silinsin mi?`, { modal: true, detail: 'Yeniden kullanmak için baştan indirmeniz gerekir.' }, 'Sil') !== 'Sil') return;
    const a = this.o.ayarlar;
    const kopya = (await modeller.yereller(a.saglayici('ollama').baseUrl)).l.map((x) => x.ad).filter((x) => { const n = modeller.HAZIR.test(x) && /-evren(\d+)k(:|$)/.exec(x)[1] * 1024; return n && x !== ad && modeller.hazirAd(String(ad), n) === x; });
    for (const x of [...kopya, String(ad)]) await modeller.sil(a.saglayici('ollama').baseUrl, x);
    for (const m of a.v.ozelModeller.filter((x) => x.saglayici === 'ollama' && x.model === ad)) a.ozelSil(m.ad);
    await YONTEM.ollamaTazele.call(this);
  },
  /**
   * Modeli ajan için hazırlar ve ana model yapar. Ollama çoğu bilgisayarda 4096 token bağlamla açar; ajanın
   * yönergesi ve araç tanımları tek başına bunu aşar. Bu yüzden uzun bağlamlı bir kopya adı oluşturulur, model yeniden inmez.
   */
  async ollamaKullan({ ad, baglam }) {
    const a = this.o.ayarlar, u = a.saglayici('ollama').baseUrl, n = BAGLAM.includes(Number(baglam)) ? Number(baglam) : a.v.yerelBaglam, onceki = a.v.saglayici, burada = a.yerelde;
    ad = String(ad);
    const i = await modeller.bilgi(u, ad), bulut = modeller.bulutMu(ad);
    if (i.gomme) throw new Error('Bu bir gömme modeli; Belgeler bölümünde kullanılır, sohbet edemez.');
    if (!i.arac && await vscode.window.showWarningMessage(`${ad} araç kullanamıyor.`, { modal: true, detail: 'Sohbet eder ama dosya okuyamaz, düzenleyemez ve skill çalıştıramaz. Ajan işleri için araç desteği olan bir model seçin.' }, 'Yine de kullan') !== 'Yine de kullan') return null;
    if (bulut && await vscode.window.showWarningMessage(`${ad} bilgisayarınızda çalışmaz.`, { modal: true, detail: "Adı “cloud” ile biten modeller Ollama'nın internetteki sunucularında çalışır; yazdıklarınız oraya gider." }, 'Yine de kullan') !== 'Yine de kullan') return null;
    let model = ad;
    const hedef = i.enCok ? Math.min(n, i.enCok) : n;
    if (!bulut && i.baglam !== hedef) { model = modeller.hazirAd(ad, hedef); await modeller.turet(u, model, ad, hedef); }
    a.saglayiciKaydet('ollama', { model, gorsel: i.gorsel });
    await YONTEM.ollamaTazele.call(this);
    a.kaydet({ saglayici: 'ollama', ...(bulut ? {} : { sonYerel: 'ollama', yerelBaglam: n }), ...(burada ? {} : { sonApi: onceki }) });
    return bulut ? 'Seçildi. Bu model internette çalışır.' : `${ad} ana model oldu (${hedef.toLocaleString('tr-TR')} token bağlam). Ek işler de bilgisayarınızda kalır.`;
  },
  ekipYaz(v) {
    const y = { ...this.o.ayarlar.v.ekip, modeller: { ...this.o.ayarlar.v.ekip.modeller } };
    if (v.acik !== undefined) y.acik = !!v.acik;
    if (v.ayni !== undefined) y.ayni = Math.min(4, Math.max(1, Math.round(Number(v.ayni)) || 3));
    if (Object.hasOwn(ekip.UZMAN, v.is || '')) y.modeller[v.is] = String(v.model || '');
    this.o.ayarlar.kaydet({ ekip: y });
  },
  yardimciYaz(v) {
    const y = { ...this.o.ayarlar.v.yardimci, modeller: { ...this.o.ayarlar.v.yardimci.modeller } };
    if (v.acik !== undefined) y.acik = !!v.acik;
    if (this.o.ayarlar.tanim(v.saglayici) && !this.o.ayarlar.tanim(v.saglayici).yerel) { y.saglayici = v.saglayici; y.modeller = {}; }
    if (yonlendir.GOREV[v.gorev]) y.modeller[v.gorev] = String(v.model || '');
    this.o.ayarlar.kaydet({ yardimci: y });
  },
  async hafizaAc() {
    const f = path.join(this.o.kok(), require('./ajan').hafizaAd(this.o.kok()));
    if (!fs.existsSync(f)) fs.writeFileSync(f, '# Proje notları\n\nAjan bu dosyayı her istekte okur. Kalıcı isteklerinizi kısa maddeler olarak yazın.\n\n- \n');
    return vscode.window.showTextDocument(vscode.Uri.file(f), { viewColumn: this.o.duzen.yan });
  },
  async saglayiciYaz({ id, baseUrl, model, gorsel, anahtar }) {
    if (!this.o.ayarlar.tanim(id)) return;
    const y = {};
    if (baseUrl !== undefined) {
      if (baseUrl && !/^https?:\/\/[^\s]+$/.test(baseUrl)) throw new Error('Adres http:// veya https:// ile başlamalı.');
      y.baseUrl = baseUrl.trim().replace(/\/+$/, '') || this.o.ayarlar.tanim(id).baseUrl;
    }
    if (model !== undefined) y.model = model.trim();
    if (gorsel !== undefined) y.gorsel = !!gorsel;
    if (anahtar !== undefined) await this.o.ayarlar.anahtarYaz(id, anahtar.trim());
    this.o.ayarlar.saglayiciKaydet(id, y);
  },
  async modelleriGetir({ id }) {
    const tum = await llm.modeller(await this.o.ayarlar.baglanti(id)), l = id === 'omniroute' ? tum.filter((m) => !modeller.gecitDisi(m)) : tum;
    if (tum.length && !l.length) throw new Error("OmniRoute açık ama API anahtarıyla bağlanmış sağlayıcı yok. OmniRoute panelinde (localhost:20128) bir sağlayıcı bağlayıp yeniden deneyin.");
    if (!l.length) throw new Error('Sunucu model listesi göndermedi. Model adını elle yazın.');
    const s = l.map(yonlendir.tanimla).filter((m) => m.tur === 'sohbet').map((m) => m.id), adlar = s.length ? s : l.map((m) => m.id), eski = this.o.ayarlar.saglayici(id).model;
    this.o.ayarlar.saglayiciKaydet(id, { modeller: adlar, katalog: l, ...(eski === 'otomatik' || adlar.includes(eski) ? {} : { model: 'otomatik' }) });
    return l.length;
  },
  async baglantiDene({ id }) {
    const b = await this.o.ayarlar.baglanti(id), t = Date.now();
    if (!b.model) throw new Error('Önce bir model seçin.');
    const y = await llm.sor(b, [{ role: 'user', content: 'Yalnızca "hazır" yaz.' }], { sinyal: AbortSignal.timeout(60000) });
    return `${b.model} yanıt verdi (${((Date.now() - t) / 1000).toFixed(1)} sn): ${y.trim().slice(0, 80)}`;
  },
  async sartlariGetir({ id }) {
    const b = await this.o.ayarlar.baglanti(id);
    if (!b.api_key) throw new Error('Önce API anahtarınızı girin.');
    const d = await llm.json(b, '/terms/status');
    if (d.accepted) return { onayli: true };
    const m = await llm.json(b, '/terms/text');
    return { onayli: false, surum: d.current_version || m.version || '1.0', metin: m.text || JSON.stringify(m, null, 2) };
  },
  // Yalnızca kullanıcı tam metni görüp düğmeye bastığında çağrılır.
  async sartlariOnayla({ id, surum }) { await llm.json(await this.o.ayarlar.baglanti(id), '/terms/accept', { govde: { version: surum } }); },

  // ajan
  ajanYaz(v) {
    const y = {};
    if (v.sicaklik !== undefined) y.sicaklik = Math.min(2, Math.max(0, Number(v.sicaklik) || 0));
    if (v.enCokAdim !== undefined) y.enCokAdim = Math.min(500, Math.max(1, Math.round(Number(v.enCokAdim)) || 150));
    if (v.onayKipi !== undefined) y.onayKipi = v.onayKipi === 'duzenlemeler' ? 'duzenlemeler' : 'sor';
    if (v.site !== undefined) { const u = String(v.site).trim(); if (u && !/^(https:\/\/[^\s]+|[\w-]+\/[\w.-]+)$/.test(u)) throw new Error('GitHub deposunu kullanici/depo biçiminde veya https:// ile başlayan bir adres yazın.'); y.site = u; }
    if (v.ciktiKlasoru !== undefined) y.ciktiKlasoru = String(v.ciktiKlasoru).trim() || 'ciktilar';
    if (v.gunlukSinir !== undefined) y.gunlukSinir = Math.max(0, Math.round(Number(v.gunlukSinir)) || 0);
    if (v.debug !== undefined) y.debug = !!v.debug;
    if (v.python !== undefined) y.python = String(v.python).trim();
    this.o.ayarlar.kaydet(y);
  },
  async klasorSec() { return (await vscode.window.showOpenDialog({ canSelectFolders: true, canSelectFiles: false, openLabel: 'Seç' }))?.[0].fsPath; },
  async pythonDurumu() { return { yol: this.o.python.yol(), surum: await this.o.python.surum() }; },
  /** Koyu, Açık veya Windows'un ayarı. */
  async temaYaz({ deger }) {
    const c = vscode.workspace.getConfiguration(), G = vscode.ConfigurationTarget.Global;
    await c.update('window.autoDetectColorScheme', deger === 'sistem', G);
    if (deger !== 'sistem') await c.update('workbench.colorTheme', deger === 'acik' ? 'Evren Açık' : 'Evren Koyu', G);
  },
  tema() { return vscode.commands.executeCommand('workbench.action.selectTheme'); },

  // belgeler
  ragYaz(v) {
    const r = { ...this.o.ayarlar.v.rag };
    if (['kapali', 'basit', 'raganything'].includes(v.motor)) r.motor = v.motor;
    if (['mineru', 'docling', 'paddleocr'].includes(v.ayristirici)) r.ayristirici = v.ayristirici;
    if (v.gommeSaglayici !== undefined) { r.gommeSaglayici = this.o.ayarlar.tanim(v.gommeSaglayici) ? v.gommeSaglayici : ''; r.gommeBoyut = 0; }
    if (v.gommeModel !== undefined && v.gommeModel !== r.gommeModel) { r.gommeModel = String(v.gommeModel).trim(); r.gommeBoyut = 0; }
    this.o.ayarlar.kaydet({ rag: r });
  },
  async gommeDene() {
    const y = await this.o.rag.istek('gomme_test');
    this.o.ayarlar.kaydet({ rag: { ...this.o.ayarlar.v.rag, gommeBoyut: y.boyut } });
    return y.boyut;
  },
  async koleksiyonlar() { return this.o.rag.motor === 'kapali' ? [] : (await this.o.rag.istek('liste')).koleksiyonlar.map((k) => ({ ad: k.ad, dosyalar: k.dosyalar.map((d) => d.ad) })); },
  belgeEkle() { return vscode.commands.executeCommand('evren.belgeEkle'); },
  async koleksiyonSil({ ad }) {
    const e = await vscode.window.showWarningMessage(`'${ad}' koleksiyonu silinsin mi?`, { modal: true, detail: 'Eklenen belgelerin arama kaydı silinir. Bilgisayarınızdaki asıl dosyalara dokunulmaz.' }, 'Sil');
    if (e) await this.o.rag.istek('sil', { koleksiyon: String(ad) });
  },
  async ragSurum() { const [kurulu, son] = await Promise.all([this.o.rag.surum(), this.o.rag.sonSurum()]); return { kurulu, son, yeni: !!son && yeniMi(son, kurulu || '0') }; },
  async ragKur() {
    const k = new AbortController();
    this.kesici.set('rag', k);
    try { return await this.o.rag.kur({ sinyal: k.signal, cikti: (d) => this.ilerleme('rag', String(d).slice(-2000)) }); } finally { this.kesici.delete('rag'); }
  },
  durdur({ konu }) { this.kesici.get(konu)?.abort(); },

  // skill'ler
  async skillDetay({ id }) {
    const s = this.o.skiller.bul(id);
    const [d, eksik, gizli] = await Promise.all([this.o.skiller.denetle(s.klasor), this.o.skiller.eksikler(s),
      Promise.all(s.ayarlar.map(async (a) => (a.gizli ? !!((await this.o.ayarlar.skillGizli(id, a.ad)) || (s.hazir && a.ad === 'HF_TOKEN' && (await this.o.ayarlar.anahtar('huggingface')))) : false)))]);
    const a = this.o.ayarlar.skillAyar(id);
    return { ...s, ...d, eksik, incelendi: s.hazir || a.sor === false || !!a.incelendi,
      ayarlar: s.ayarlar.map((x, i) => ({ ...x, deger: x.gizli ? '' : a.ayarlar?.[x.ad] ?? x.varsayilan ?? '', dolu: gizli[i] })) };
  },
  skillEtkin({ id, etkin }) { this.o.skiller.bul(id); this.o.ayarlar.skillAyarYaz(id, { etkin: !!etkin, ...(etkin ? { incelendi: true } : {}) }); },
  /** İsteğe bağlı skill'in kutusu işaretlenince: indirir, dener, ancak ondan sonra açar. */
  async skillHazirla({ id }) {
    const konu = 'hazirla:' + id, sk = this.o.skiller.bul(id);
    if (!sk.hazir || !sk.istegeBagli) throw new Error('Bu skill buradan hazırlanamaz.');
    if (this.kesici.has(konu)) throw new Error('İndirme zaten sürüyor.');
    const k = new AbortController(); this.kesici.set(konu, k);
    try {
      await this.o.skiller.hazirla(this.o.skiller.bul(id), { calismaKlasoru: this.o.kok(), sinyal: k.signal, cikti: (d) => this.ilerleme(konu, String(d).trim().split('\n').at(-1).slice(0, 200)) });
      if (k.signal.aborted) throw new Error('Durduruldu.');
      this.o.ayarlar.skillAyarYaz(id, { etkin: true, incelendi: true });
    } finally { this.kesici.delete(konu); }
    this.o.sohbet.durumGonder(); this.tazele();
  },
  async skillIndirileniSil({ id }) {
    const s = this.o.skiller.bul(id);
    if (!await vscode.window.showWarningMessage(`'${s.baslik}' için indirilenler silinsin mi?`, { modal: true, detail: 'İndirilen model, kütüphaneler ve dosyalarınızdan hesaplanan vektörler silinir. Asıl dosyalarınıza dokunulmaz. Yeniden işaretlerseniz model tekrar iner.' }, 'Sil')) return undefined;
    this.o.ayarlar.skillAyarYaz(id, { etkin: false });
    const y = await this.o.skiller.indirileniSil(s, { calismaKlasoru: this.o.kok() });
    this.o.sohbet.durumGonder(); this.tazele();
    return y;
  },
  skillSor({ id, sor }) { this.o.skiller.bul(id); this.o.ayarlar.skillAyarYaz(id, { sor: !!sor, incelendi: true }); },
  async skillAyarYaz({ id, ad, deger }) {
    const x = this.o.skiller.bul(id).ayarlar.find((k) => k.ad === ad);
    if (!x) return;
    if (x.gizli) await this.o.ayarlar.skillGizliYaz(id, ad, String(deger).trim());
    else this.o.ayarlar.skillAyarYaz(id, { ayarlar: { ...(this.o.ayarlar.skillAyar(id).ayarlar || {}), [ad]: String(deger).trim() } });
  },
  async skillKutuphane({ id }) {
    const s = this.o.skiller.bul(id);
    await this.o.skiller.kutuphaneKur(s, await this.o.skiller.eksikler(s), { cikti: (d) => this.ilerleme('kutuphane', String(d).slice(-1500)) });
  },
  async skillDene({ id, arac, girdi }) {
    const s = this.o.skiller.bul(id);
    const a = s.araclar.find((x) => x.ad === arac);
    let g;
    try { g = JSON.parse(girdi || '{}'); } catch (e) { throw new Error('Girdi geçerli JSON değil: ' + e.message); }
    const c = this.o.ayarlar.v.ciktiKlasoru, kok = this.o.kok();
    return this.o.skiller.calistir(s, a, g, { calismaKlasoru: kok, ciktiKlasoru: path.isAbsolute(c) ? c : path.join(kok, c), cikti: (d) => this.ilerleme('dene', d) });
  },
  dosyaAc({ yol }) { return this.o.sohbet.dosyaAc(yol); },
  skillDosyaAc({ id, dosya }) { return vscode.window.showTextDocument(vscode.Uri.file(this.o.skiller.dosyaYolu(this.o.skiller.bul(id), dosya)), { viewColumn: vscode.ViewColumn.Beside, preview: true }); },
  skillKlasor({ id }) { return vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(path.join(this.o.skiller.bul(id).klasor, 'SKILL.md'))); },
  skillPaketle({ id }) { return this.paketle(id); },
  async paketListe() { const l = await this.o.site.paketler(this.o.skiller.liste); return l && { paketler: l, onerme: !!this.o.site.onermeAdresi() }; },
  /** İndirir, özeti doğrular, kapalı olarak kurar. Güncellemede girilen ayarlar kalır; yeni kod yeniden incelenene kadar çalışmaz. */
  async paketKur({ id }) {
    const p = (await this.o.site.paketler(this.o.skiller.liste) || []).find((x) => x.id === id);
    if (!p || p.durum === 'hazir') throw new Error('Bu paket kurulamıyor.');
    const f = await this.o.site.indir(p.dosya, p.sha256, `${id}.evrenskill`, null, AbortSignal.timeout(600000));
    let r;
    try {
      r = await this.o.skiller.getir(f);
      const s = r.skiller.find((x) => x.id === id);
      if (!s || r.skiller.length !== 1) throw new Error('Paketin içeriği listedeki adla uyuşmuyor. Kurulmadı.');
      if (p.durum === 'guncelle' && this.o.skiller.bul(id).hazir) this.o.skiller.hazirGuncelle(s);
      else this.o.skiller.kur(s, `Paket listesi: ${this.o.site.kaynak().depo || this.o.ayarlar.v.site}`, p.durum !== 'yeni');
    } finally { fs.rmSync(path.dirname(f), { recursive: true, force: true }); if (r) fs.rmSync(r.gecici, { recursive: true, force: true }); }
    await this.o.site.skillYenilik(this.o.skiller.liste); this.o.sohbet.durumGonder(); this.tazele();
  },
  /** Bütün güncellemeleri sırayla kurar; biri olmazsa ötekiler sürer. */
  async paketHepsi() {
    const l = (await this.o.site.paketler(this.o.skiller.liste) || []).filter((x) => x.durum === 'guncelle'), hatalar = [];
    for (const p of l) { this.ilerleme('paket', `${p.baslik} (${l.indexOf(p) + 1}/${l.length})`); await YONTEM.paketKur.call(this, { id: p.id }).catch((e) => hatalar.push(`${p.baslik}: ${e.message}`)); }
    if (hatalar.length) throw new Error(`${l.length - hatalar.length} skill güncellendi. Güncellenemeyen: ${hatalar.join(' | ')}`);
    return l.length ? `${l.length} skill güncellendi.` : 'Güncellenecek skill yok.';
  },
  skillAsil({ id }) { this.o.skiller.asilaDon(id); this.tazele(); },
  paketOner() { const a = this.o.site.onermeAdresi(); if (a) return vscode.env.openExternal(vscode.Uri.parse(a)); },
  skillYenile() { this.o.skiller.yenile(); this.tazele(); },
  async skillSil({ id }) {
    const s = this.o.skiller.bul(id);
    if (!await vscode.window.showWarningMessage(`'${s.baslik}' silinsin mi?`, { modal: true, detail: 'Skill dosyaları ve girdiğiniz ayarları bu bilgisayardan silinir.' }, 'Sil')) return false;
    this.o.skiller.sil(s);
    return true;
  },
  async pySec() {
    const l = await vscode.window.showOpenDialog({ canSelectMany: true, filters: { Python: ['py'] }, openLabel: 'Dönüştür', title: 'Skill yapılacak Python dosyaları' });
    return l ? this.o.skiller.incele(l.map((u) => u.fsPath)) : null;
  },
  async paketSec() {
    const l = await vscode.window.showOpenDialog({ canSelectFiles: true, filters: { 'Skill paketi': ['evrenskill', 'zip', 'skill'] }, openLabel: 'İçe aktar' });
    return l ? this.iceAktar(l[0].fsPath) : null;
  },
  async klasorIceAktar() {
    const l = await vscode.window.showOpenDialog({ canSelectFiles: false, canSelectFolders: true, openLabel: 'İçe aktar', title: 'SKILL.md içeren klasör' });
    return l ? this.iceAktar(l[0].fsPath) : null;
  },
  adresIceAktar({ adres }) { return this.iceAktar(String(adres).trim()); },
  async bosSkill({ id, baslik }) {
    const s = this.o.skiller.bosOlustur(id, baslik || id);
    const d = s.araclar[0].dosya;
    await YONTEM.skillDosyaAc.call(this, { id, dosya: d });
    return s.id;
  },
  async taslakKaydet({ taslak }) { return (await this.o.skiller.taslakKaydet(taslak)).id; },
  async taslakYaz({ taslak }) {
    const kod = Object.entries(taslak.kopya).map(([k, v]) => `# ${k}\n${v}`).join('\n\n').slice(0, 60000);
    const y = await llm.sor((await this.o.ayarlar.skillBaglanti()) || (() => { throw new Error('Ek işler için bir API anahtarı girin.'); })(), [
      { role: 'system', content: 'Python kodunu bir yapay zekâ ajanının kullanacağı skill olarak belgeliyorsun. Yalnızca JSON döndür.' },
      { role: 'user', content: `Aşağıdaki kod için Türkçe açıklama yaz. Biçim:\n{"baslik":"en çok 4 kelime","aciklama":"skill'in ne yaptığı ve ne zaman kullanılacağı, tek cümle","talimat":"modele kullanım notları, 2-5 markdown madde","araclar":{"arac_adi":{"aciklama":"tek cümle","parametreler":{"parametre":"kısa açıklama"}}}}\n\nAraçlar: ${taslak.araclar.filter((a) => a.secili).map((a) => `${a.ad}(${Object.keys(a.parametreler.properties).join(', ')})`).join('; ')}\n\n${kod}` }],
      { sinyal: AbortSignal.timeout(180000) });
    const m = /\{[\s\S]*\}/.exec(y);
    if (!m) throw new Error('Model beklenen biçimde yanıt vermedi. Yeniden deneyin.');
    return JSON.parse(m[0]);
  },
  async telefonYeni() {
    await this.o.telefon.yeniEslesme();
    this.tazele();
    return 'Yeni 256-bit karekod oluşturuldu. Telefonunuzdan okutun.';
  },
  async telefonKopar() {
    const onay = await vscode.window.showWarningMessage(
      'Telefon eşleşmesi koparılsın mı?',
      { modal: true, detail: '256-bit anahtar bu bilgisayardan kalıcı olarak silinir ve bağlı telefon anında çıkarılır.' },
      'Eşleşmeyi Kopar'
    );
    if (onay !== 'Eşleşmeyi Kopar') return '';
    await this.o.telefon.kopar();
    this.tazele();
    return 'Telefon eşleşmesi koparıldı.';
  },
  async telefonAyar({ sunucu, kopru }) {
    const ek = {};
    if (typeof sunucu === 'string') {
      const s = sunucu.trim().replace(/\/+$/, '');
      if (s && !/^https:\/\//i.test(s) && !/^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(s)) throw new Error('Sunucu adresi https:// ile başlamalı.');
      ek.sunucu = s || 'https://nogai.com.tr';
    }
    if (typeof kopru === 'boolean') ek.kopru = kopru;
    this.o.telefon.ayarYaz(ek);
    if (this.o.telefon.anahtar && !this.o.telefon.bagli) this.o.telefon.baglan();
    this.tazele();
  },
  async telefonAnahtarIndir() {
    const d = this.o.telefon.durumBilgisi();
    if (!d.anahtarB64) throw new Error('Önce karekod oluşturun.');
    const u = await vscode.window.showSaveDialog({ defaultUri: vscode.Uri.file(path.join(this.o.kok(), 'nogai-telefon.key')), filters: { 'NogAi 256-bit Anahtar': ['key'] }, saveLabel: 'Kaydet' });
    if (!u) return '';
    fs.writeFileSync(u.fsPath, d.anahtarB64 + '\n', { mode: 0o600 });
    return '256-bit .key dosyası kaydedildi. Bu dosyayı yalnızca kendi telefonunuzla paylaşın.';
  },
  async telefonAnahtarYukle() {
    const l = await vscode.window.showOpenDialog({ canSelectMany: false, filters: { 'NogAi Anahtar': ['key', 'txt'] }, openLabel: 'Yükle' });
    if (!l?.length) return '';
    const metin = fs.readFileSync(l[0].fsPath, 'utf8').trim();
    await this.o.telefon.anahtarYukle(metin);
    this.tazele();
    return '256-bit anahtar yüklendi ve bağlantı başlatıldı.';
  },
};

Object.assign(YONTEM, require('./gorselpanel').YONTEM, require('./depopanel').YONTEM, require('./masaustupanel').YONTEM, require('./antigravitypanel').YONTEM);

module.exports = { AyarPaneli, YONTEM };
