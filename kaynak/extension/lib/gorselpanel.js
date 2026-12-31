'use strict';
// Ayarlar > Görsel modeli sayfasının yöntemleri. this: AyarPaneli
const vscode = require('vscode');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { MODELLER } = require('./gorselmodel');
const api = require('./gorselapi');
const { icindeki } = require('./yol');

const gb = (b) => `${(b / 1e9).toFixed(1).replace('.', ',')} GB`;
const RESIM = { Görsel: ['png', 'jpg', 'jpeg', 'webp', 'bmp'] };
/** İlerleme sayfaya gider; sayfa kapanıp açılırsa son durum yeniden gösterilir. */
const ilerle = (panel) => (x) => { if (!x.gorsel) panel.o.gorsel.son = x; panel.ilerleme('gorsel', x); };
const anahtarYaz = async (panel, servis, deger) => {
  const a = panel.o.ayarlar, x = (await api.durum(panel.o)).find((y) => y.id === servis);
  for (const { ad, gizli } of x?.ayarlar || []) {
    const d = deger(ad);
    if (d === undefined) continue;
    if (gizli) await a.skillGizliYaz(api.SKILL, ad, d); else a.skillAyarYaz(api.SKILL, { ayarlar: { ...(a.skillAyar(api.SKILL).ayarlar || {}), [ad]: d } });
  }
};
/** Sayfa yalnızca çıktı klasöründeki görselleri açtırabilir. */
const uretilen = (panel, yol) => {
  const f = path.resolve(String(yol));
  if ((!icindeki([panel.o.gorsel.cikti()], f) && !panel.o.gorsel.gecmis().some((x) => path.resolve(x.yol) === f)) || !/\.(png|jpe?g|webp)$/i.test(f)) throw new Error('Bu dosya açılamaz.');
  if (!fs.existsSync(f)) throw new Error('Görsel dosyası taşınmış veya silinmiş.');
  return f;
};
/** Sayfa görünmüyorken biten iş bildirilir. */
const bitti = async (panel, is) => {
  const r = await is;
  if (r?.gorseller?.length && !panel.p?.visible) vscode.window.showInformationMessage(`${r.gorseller.length} görsel hazır.`, 'Klasörde göster').then((x) => x && vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(r.gorseller[0].yol)));
  return r;
};
const secilenYollar = (panel) => (panel.gorselYollar ||= new Set());

const YONTEM = {
  async gorselDurum({ tazele } = {}) {
    const servisler = await api.durum(this.o).catch((e) => ({ hata: e.message }));
    return { ...(await this.o.gorsel.durum(tazele)), yer: this.o.gorsel.yer, servisler: servisler.hata ? [] : servisler, servisHata: servisler.hata || '', son: this.o.gorsel.is ? this.o.gorsel.son : null };
  },
  gorselYer({ yer }) { this.o.ayarlar.kaydet({ gorsel: { ...this.o.ayarlar.v.gorsel, yer: yer === 'yerel' ? 'yerel' : 'api' } }); },
  /** Boş bırakılan alan değişmez. */
  gorselAnahtar({ servis, degerler }) { return anahtarYaz(this, servis, (ad) => String(degerler?.[ad] || '').trim() || undefined); },
  gorselAnahtarSil({ servis }) { return anahtarYaz(this, servis, () => ''); },
  async gorselApiUret(v) {
    if (v.girdi && !secilenYollar(this).has(v.girdi)) throw new Error('Düzenlenecek görseli yeniden seçin.');
    return bitti(this, api.uret(this.o, v, { ilerle: ilerle(this) }));
  },
  async gorselKur({ model }) {
    const g = this.o.gorsel, d = await g.durum(true), m = MODELLER[model], ortam = !d.kurulu || d.guncelle, eksik = m ? g.eksikBoyut(model) : 0;
    if (ortam || eksik) {
      const satir = [ortam && `ComfyUI (GPL-3.0) ve PyTorch: kurulunca yaklaşık ${gb(d.kurulumYeri)} yer kaplar.`, m && eksik && `${m.ad}: ${gb(eksik)} indirilecek. Lisans: ${m.lisans}. ${m.sart}`, `Model klasörü: ${d.modelKlasoru}`,
        ortam && d.kart.kur === 'cpu' && 'Desteklenen bir ekran kartı bulunamadı. Görsel üretimi işlemcide çok yavaş çalışır, eğitim yapılamaz.'].filter(Boolean);
      if (await vscode.window.showWarningMessage(ortam ? 'Görsel modeli bu bilgisayara kurulsun mu?' : `${m.ad} indirilsin mi?`, { modal: true, detail: satir.join('\n\n') }, 'Kur ve indir') !== 'Kur ve indir') return null;
    }
    await g.kur(model, { ilerle: ilerle(this) });
    return m ? `${m.ad} hazır.` : 'Kurulum tamamlandı.';
  },
  gorselGunluk() {
    const f = this.o.gorsel.gunlukYolu();
    if (!fs.existsSync(f)) throw new Error('Henüz günlük yok.');
    return vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(f));
  },
  gorselDurdur() { this.o.gorsel.durdurIs(); },
  gorselCeviri({ acik }) { this.o.ayarlar.kaydet({ gorsel: { ...this.o.ayarlar.v.gorsel, ceviri: !!acik } }); },
  async gorselKlasorSec() {
    const u = (await vscode.window.showOpenDialog({ canSelectFolders: true, canSelectFiles: false, openLabel: 'Seç', title: 'Model klasörü (ComfyUI kullanıyorsanız içindeki models klasörü)' }))?.[0];
    if (!u) return null;
    if (this.o.gorsel.is) throw new Error('Süren iş bitince değiştirin.');
    this.o.ayarlar.kaydet({ gorsel: { ...this.o.ayarlar.v.gorsel, modeller: u.fsPath } });
    return 'Model klasörü değişti. Klasörde duran modeller yeniden indirilmez.';
  },
  /** Şablon dosyasının yolu ayarlarda durur; sayfa yol göndermez, yalnızca adını görür. */
  async istemSablonuSec() {
    const u = (await vscode.window.showOpenDialog({ filters: { 'İstem şablonu': ['txt'] }, openLabel: 'Seç', title: 'İstem şablonu dosyası' }))?.[0];
    if (!u) return null;
    this.o.ayarlar.kaydet({ gorsel: { ...this.o.ayarlar.v.gorsel, istemSablonu: u.fsPath } });
    return path.basename(u.fsPath);
  },
  /** Örnek şablonu kullanıcının seçtiği yere kopyalar, seçer ve düzenlemesi için açar. */
  async istemSablonuOrnek({ ornek }) {
    const ad = ornek === 'duygu' ? 'duygu-sablonu.txt' : 'cesit-sablonu.txt';
    const h = await vscode.window.showSaveDialog({ title: 'Örnek şablonu kaydet', saveLabel: 'Kaydet', filters: { 'İstem şablonu': ['txt'] }, defaultUri: vscode.Uri.file(path.join(this.o.gorsel.cikti(), '..', ad)) });
    if (!h) return null;
    fs.copyFileSync(path.join(__dirname, '..', 'sablonlar', ad), h.fsPath);
    this.o.ayarlar.kaydet({ gorsel: { ...this.o.ayarlar.v.gorsel, istemSablonu: h.fsPath } });
    await YONTEM.istemSablonuAc.call(this);
    return path.basename(h.fsPath);
  },
  async istemSablonuAc() {
    const f = this.o.gorsel.istemSablonu;
    if (!f || !fs.existsSync(f)) throw new Error('Şablon dosyası taşınmış veya silinmiş. Yeniden seçin.');
    await vscode.window.showTextDocument(vscode.Uri.file(f), { preview: false });
  },
  /** Üretmeden önce şablondan çıkacak istemler. */
  istemSablonuGoster({ konu }) { return this.o.gorsel.sablondan(konu); },
  gorselSayfasi({ id }) { if (Object.hasOwn(MODELLER, id)) return vscode.env.openExternal(vscode.Uri.parse(MODELLER[id].sayfa)); },
  /** Üret bölümünün şablon ve referans görselleri; birden çok seçilebilir. */
  async gorselGirdilerSec() {
    const l = await vscode.window.showOpenDialog({ canSelectMany: true, filters: RESIM, openLabel: 'Ekle', title: 'Şablon veya referans görselleri' });
    if (!l) return null;
    const y = l.slice(0, 40).map((u) => u.fsPath);
    for (const x of y) secilenYollar(this).add(x);
    const r = (await this.o.gorsel.kucult(y, 320)).liste.map((x) => ({ ...x, ad: path.basename(x.yol) }));
    if (r.every((x) => x.hata)) throw new Error('Seçilen görsel açılamadı.');
    return r;
  },
  async gorselGirdiSec() {
    const u = (await vscode.window.showOpenDialog({ filters: RESIM, openLabel: 'Seç', title: 'Başlangıç görseli' }))?.[0];
    if (!u) return null;
    secilenYollar(this).add(u.fsPath);
    const r = (await this.o.gorsel.kucult([u.fsPath], 320)).liste[0];
    if (r.hata) throw new Error('Bu görsel açılamadı.');
    return { ...r, ad: path.basename(u.fsPath) };
  },
  gorselUret(v) {
    // Sayfa yalnızca kullanıcının seçim penceresinden seçtiği dosyaları kullanabilir.
    if ((v.girdiler || []).some((x) => !secilenYollar(this).has(x.yol))) throw new Error('Görselleri yeniden seçin.');
    delete v.girdi;
    return bitti(this, this.o.gorsel.uret(v, { ilerle: ilerle(this) }));
  },
  gorselBolgeKaydet({ girdiler, saydam }) {
    if (!Array.isArray(girdiler) || girdiler.some((x) => !secilenYollar(this).has(x.yol))) throw new Error('Şablon görseli yeniden seçin.');
    return this.o.gorsel.bolgeKaydet(girdiler, saydam);
  },
  gorselGecmis({ bas }) { return this.o.gorsel.gecmisSayfa(Math.max(0, Number(bas) || 0), 24); },
  /** Üretilmiş görseli referans olarak kullanıma açar. */
  async gorselReferans({ yol }) {
    const f = uretilen(this, yol); secilenYollar(this).add(f);
    const r = (await this.o.gorsel.kucult([f], 320)).liste[0];
    if (r.hata) throw new Error('Bu görsel açılamadı.');
    return { ...r, ad: path.basename(f) };
  },
  gorselBolgeBul({ yol }) {
    if (!secilenYollar(this).has(yol)) throw new Error('Şablon görseli yeniden seçin.');
    return this.o.gorsel.bolgeBul(yol);
  },
  /** API sayfasında yazılan ölçünün nasıl elde edileceği. */
  gorselOlcuBilgi(v) { return api.olcuBilgi(this.o, v); },
  /** Kullanıcının kendi biçimleri. */
  gorselBicimler({ liste }) {
    const kenar = (v) => { const n = Math.round(Number(v)); if (!(n >= 16 && n <= 8192)) throw new Error('En ve boy 16 ile 8192 piksel arasında olmalı.'); return n; };
    this.o.ayarlar.kaydet({ gorsel: { ...this.o.ayarlar.v.gorsel, bicimler: (Array.isArray(liste) ? liste : []).slice(0, 40).map((b) => ({ ad: String(b.ad || '').trim().slice(0, 40) || `${kenar(b.en)}×${kenar(b.boy)}`, en: kenar(b.en), boy: kenar(b.boy) })) } });
  },
  /** Tam ekranda gösterilecek asıl görsel. */
  gorselTam({ yol }) { const f = uretilen(this, yol); return `data:image/${{ '.jpg': 'jpeg', '.jpeg': 'jpeg', '.webp': 'webp' }[path.extname(f).toLowerCase()] || 'png'};base64,${fs.readFileSync(f).toString('base64')}`; },
  /** Web görünümünün tam ekran izni yoktur; pencere, görsel kapanana kadar tam ekran yapılır. */
  async gorselTamEkran({ acik }) {
    if (!!acik === !!this.tamEkran) return;
    this.tamEkran = !!acik;
    await vscode.commands.executeCommand('workbench.action.toggleZenMode');
  },
  async gorselKaydet({ yol }) {
    const f = uretilen(this, yol), uz = path.extname(f).slice(1) || 'png';
    const h = await vscode.window.showSaveDialog({ title: 'Görseli kaydet', saveLabel: 'Kaydet', filters: { Görsel: [uz] }, defaultUri: vscode.Uri.file(path.join(this.kayitKlasoru || path.join(os.homedir(), 'Downloads'), path.basename(f))) });
    if (!h) return null;
    this.kayitKlasoru = path.dirname(h.fsPath);
    if (path.resolve(h.fsPath) !== path.resolve(f)) fs.copyFileSync(f, h.fsPath);
    return h.fsPath;
  },
  gorselGoster({ yol }) { return vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(String(yol))); },
  async egitimResimSec() {
    const l = await vscode.window.showOpenDialog({ canSelectMany: true, filters: RESIM, openLabel: 'Ekle', title: 'Eğitim görselleri' });
    if (!l) return null;
    const y = l.slice(0, 200).map((u) => u.fsPath);
    for (const x of y) secilenYollar(this).add(x);
    return (await this.o.gorsel.kucult(y, 180)).liste.map((r) => ({ ...r, ad: path.basename(r.yol) }));
  },
  async egitimAcikla({ yollar, tetik }) {
    if (!Array.isArray(yollar) || yollar.some((y) => !secilenYollar(this).has(y))) throw new Error('Görselleri yeniden seçin.');
    const b = await this.o.ayarlar.gorevBaglanti('gorsel');
    if (b && !b.baglam && await vscode.window.showWarningMessage(`${yollar.length} görsel ${b.ad} hesabınızdaki modele gönderilsin mi?`, { modal: true, detail: `Açıklamaları ${b.model} yazar. Görseller ${b.base_url} adresine gider ve kredi harcar. Göndermek istemezseniz açıklamaları kendiniz yazabilir veya boş bırakabilirsiniz.` }, 'Gönder') !== 'Gönder') return null;
    return this.o.gorsel.acikla(yollar, String(tetik || 'subject'), { ilerle: ilerle(this) });
  },
  async egitimBaslat(v) {
    if (!Array.isArray(v.resimler) || v.resimler.some((r) => !secilenYollar(this).has(r.yol))) throw new Error('Görselleri yeniden seçin.');
    try {
      const r = await this.o.gorsel.egit(v, { ilerle: ilerle(this) });
      vscode.window.showInformationMessage(`"${r.baslik}" modeli hazır. Ayarlar > Görsel modeli > Üret bölümünden kullanabilirsiniz.`);
      return r;
    } catch (e) { if (!/^Durduruldu/.test(e.message) && !this.p?.visible) vscode.window.showErrorMessage(`Eğitim tamamlanamadı: ${e.message}`); throw e; }
  },
  async loraSil({ ad }) {
    const l = this.o.gorsel.loralar().find((x) => x.ad === ad);
    if (!l || await vscode.window.showWarningMessage(`"${l.baslik}" silinsin mi?`, { modal: true, detail: 'Eğitilmiş model bu bilgisayardan silinir. Geri almak için yeniden eğitmeniz gerekir.' }, 'Sil') !== 'Sil') return;
    this.o.gorsel.loraSil(ad);
  },
  loraGoster({ ad }) { const l = this.o.gorsel.loralar().find((x) => x.ad === ad); if (l) return vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(path.join(this.o.gorsel.modelKlasoru(), 'loras', l.ad))); },
};

module.exports = { YONTEM };
