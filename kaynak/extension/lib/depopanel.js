'use strict';
// Ayarlar > GitHub ve depolar: hesap bağlama ve klasör eşleştirme.
const vscode = require('vscode');
const { TUR, ANAHTAR_SAYFASI } = require('./depo');

function ozet(o) {
  const v = o.depolar.v;
  return { turler: Object.entries(TUR).map(([id, t]) => ({ id, ad: t.ad, adres: t.adres })), hesaplar: v.hesaplar.map((h) => ({ ...h, turAd: TUR[h.tur]?.ad || h.tur })), klasorler: v.klasorler, acik: o.kok() };
}

const YONTEM = {
  async depoHesapEkle(v) { const h = await this.o.depolar.hesapEkle(v); return `${h.kullanici} hesabı bağlandı.`; },
  async depoHesapSil({ id }) {
    const h = this.o.depolar.v.hesaplar.find((x) => x.id === id);
    if (!h || await vscode.window.showWarningMessage(`${h.kullanici} hesabının bağlantısı kaldırılsın mı?`, { modal: true, detail: 'Anahtar bu bilgisayardan silinir. Depolarınıza ve klasörlerinize dokunulmaz. Anahtarı tümüyle geçersiz kılmak için servisin kendi sayfasından da silin.' }, 'Kaldır') !== 'Kaldır') return;
    return this.o.depolar.hesapSil(id);
  },
  depoAnahtarSayfasi({ tur, adres }) {
    if (!Object.hasOwn(ANAHTAR_SAYFASI, tur)) return;
    const u = new URL(String(adres || '').trim() || TUR[tur === 'githubDar' ? 'github' : tur].adres);
    if (u.protocol !== 'https:') throw new Error('Sunucu adresi https:// ile başlamalı.');
    return vscode.env.openExternal(vscode.Uri.parse(ANAHTAR_SAYFASI[tur](u.origin + u.pathname.replace(/\/+$/, '')), true));
  },
  async depoKlasorSec() { return (await vscode.window.showOpenDialog({ canSelectFolders: true, canSelectFiles: false, openLabel: 'Seç', title: 'Depoya gönderilecek klasör' }))?.[0].fsPath; },
  async depoListesi() { return (await this.o.depolar.depolarim()).map((x) => x.url); },
  async depoEslesmeYaz({ kok, depo, dal, dogrudan }) {
    if (!kok || !require('fs').existsSync(kok)) throw new Error('Klasörü seçin.');
    if (!String(depo || '').trim()) throw new Error('Depo adını yazın.');
    if (dogrudan && !this.o.depolar.esles(kok)?.dogrudan && await vscode.window.showWarningMessage('Bu klasör sormadan gönderilsin mi?', { modal: true, detail: `Klasör: ${kok}\nDepo: ${this.o.depolar.hedef(depo).gorunen}\n\nSohbette göndermesini istediğinizde dosyalar onay kartı çıkmadan gönderilir, Turbo açıkken de böyledir. Dosyalarda anahtar veya şifreye benzeyen bir metin bulunursa yine sorulur.` }, 'Sormadan gönder') !== 'Sormadan gönder') dogrudan = false;
    this.o.depolar.eslesmeYaz({ kok, depo, dal: String(dal || '').trim(), dogrudan: !!dogrudan });
    return 'Kaydedildi.';
  },
  depoEslesmeSil({ kok }) { return this.o.depolar.eslesmeSil(kok); },
};
module.exports = { YONTEM, ozet };
