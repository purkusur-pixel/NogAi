'use strict';
// Claude Desktop bağlantısının uygulama tarafı: onay penceresi, eklentinin kurulması ve ayar sayfasının verisi.
const vscode = require('vscode');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { Ajan } = require('./ajan');
const { Masaustu, kisaFark } = require('./masaustu');

function kur(o) {
  const { ayarlar, sohbet, panel } = o;
  let saat = null;
  const m = new Masaustu({
    dosya: path.join(o.depo, 'claude-masaustu.json'),
    guvenli: () => vscode.workspace.isTrusted,
    kullanim: (ad, model, k) => ayarlar.kullanimEkle(ad, model, k, false),
    degisti: () => { saat ??= setTimeout(() => { saat = null; panel.p?.webview.postMessage({ t: 'masaustu', d: durum(o) }); }, 300); },
    ajanYap: (kopru) => new Ajan({ ...o, kok: o.kok(), izinliAraclar: new Set(), kopru }),
    sor: (istek, fark) => sor(o, sohbet, istek, fark),
  });
  return m;
}

/** Her istek NogAi Studio penceresinde sorulur; pencere kapatılırsa izin verilmemiş sayılır. */
async function sor(o, sohbet, istek, fark) {
  const ayrinti = String(istek.ayrinti || ''), uzun = ayrinti.length > 1500, HEP = 'Uygulama kapanana dek sorma', TAM = 'Tamamını gör';
  const detail = [`Claude Desktop istiyor · Klasör: ${o.kok()}`, uzun ? `${ayrinti.slice(0, 1500)}\n… ${ayrinti.length - 1500} karakter daha var. Karar vermeden önce tamamını görün.` : ayrinti, fark && kisaFark(fark)].filter(Boolean).join('\n\n');
  const s = await vscode.window.showWarningMessage(istek.baslik, { modal: true, detail }, 'İzin ver', ...(fark || uzun ? [TAM] : []), ...(istek.anahtar ? [HEP] : []));
  if (s !== TAM) return { izin: s === 'İzin ver' || s === HEP, hep: s === HEP };
  const id = require('crypto').randomUUID();
  sohbet.farkVerisi.set(id, fark || { yol: path.join(o.kok(), 'istek.txt'), once: '', sonra: ayrinti });
  try {
    await sohbet.farkAc(id);
    return { izin: (await vscode.window.showWarningMessage(`Claude Desktop: ${istek.baslik}`, 'İzin ver', 'Reddet')) === 'İzin ver' };
  } finally { sohbet.farkVerisi.delete(id); }
}

function durum(o) { const m = o.masaustu; return { acik: !!m?.acik, son: m?.son || 0, klasor: o.kok(), gunluk: (m?.gunluk || []).slice(0, 15) }; }

const YONTEM = {
  masaustuDurum() { return durum(this.o); },
  /** Bağlantıyı açar, eklenti dosyasını İndirilenler'e yazar ve Claude Desktop'ta açar. Kurulumu kullanıcı orada onaylar. */
  async masaustuEkle() {
    const o = this.o, ind = path.join(os.homedir(), 'Downloads');
    await o.masaustu.baslat();
    o.ayarlar.kaydet({ masaustu: { acik: true } });
    const f = o.masaustu.paket(path.join(fs.existsSync(ind) ? ind : os.homedir(), 'NogAi-Studio-Claude-Desktop.mcpb'), { kaynak: path.join(o.context.extensionPath, 'masaustu'), surum: o.context.extension.packageJSON.version });
    const acildi = await Promise.resolve(vscode.env.openExternal(vscode.Uri.file(f))).catch(() => false);
    return `${acildi ? "Claude Desktop'ta açılan pencerede Yükle (Install) deyin." : 'Dosya kendiliğinden açılamadı.'} Pencere gelmediyse aşağıdaki “Elle ekleme” adımlarını izleyin. Dosya: ${f}`;
  },
  masaustuKlasor() { const f = [path.join(os.homedir(), 'Downloads'), os.homedir()].map((k) => path.join(k, 'NogAi-Studio-Claude-Desktop.mcpb')).find((x) => fs.existsSync(x)); if (!f) throw new Error("Önce “Claude Desktop'a ekle” düğmesine basın."); return vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(f)); },
  async masaustuYaz({ acik }) {
    const o = this.o;
    if (acik) await o.masaustu.baslat(); else o.masaustu.durdur();
    o.ayarlar.kaydet({ masaustu: { acik: !!acik } });
  },
};

module.exports = { kur, durum, YONTEM };
