'use strict';
// .svg dosyalarını NogAi Studio içinde elle düzenleme ekranıyla açar.
// Ekranın kendisi svg-cizici skill'inin duzenleyici/ klasöründedir; burada yalnızca dosya ve webview bağlanır.
const vscode = require('vscode');
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');

class SvgDuzenle {
  constructor(o) { this.o = o; }

  skill() {
    const s = this.o.skiller.liste.find((x) => /^svg-cizici(-\d+)?$/.test(x.id) && fs.existsSync(path.join(x.klasor, 'duzenleyici', 'duzenleyici.js')));
    if (!s) throw new Error('SVG çizici skill\'i kurulu değil.');
    return s;
  }

  resolveCustomTextEditor(belge, panel) {
    const w = panel.webview, kok = vscode.Uri.file(path.join(this.skill().klasor, 'duzenleyici'));
    const u = (a) => w.asWebviewUri(vscode.Uri.joinPath(kok, a)), nonce = crypto.randomBytes(16).toString('base64');
    w.options = { enableScripts: true, localResourceRoots: [kok] };
    let son = null;                                       // ekranın bildiği son metin
    const gonder = () => { son = belge.getText(); w.postMessage({ t: 'veri', svg: son, ad: path.basename(belge.uri.fsPath), yol: belge.uri.fsPath }); };
    const isle = {
      kaydet: async ({ svg }) => {
        son = String(svg);
        const d = new vscode.WorkspaceEdit();
        d.replace(belge.uri, new vscode.Range(0, 0, belge.lineCount, 0), son);
        if (!await vscode.workspace.applyEdit(d) || !await belge.save()) throw new Error('Dosya kaydedilemedi.');
        son = belge.getText();
        return {};
      },
      aktar: async (m) => {
        const s = this.skill(), arac = s.araclar.find((a) => a.ad === 'cizim_aktar'), kokYol = this.o.kok(), c = this.o.ayarlar.v.ciktiKlasoru || 'ciktilar';
        const g = fs.mkdtempSync(path.join(os.tmpdir(), 'evren-svg-')), f = path.join(g, 'cizim.svg'), ad = path.basename(belge.uri.fsPath, path.extname(belge.uri.fsPath)), dpi = Number(m.dpi) || 300;
        try {
          fs.writeFileSync(f, String(m.svg));
          const y = await this.o.skiller.calistir(s, arac, { dosya: f, bicimler: String(m.bicim), dpi, genislik_mm: Number(m.mm) || 0, dosya_adi: ['pdf', 'svg'].includes(m.bicim) ? ad : `${ad}-${dpi}dpi` }, { calismaKlasoru: kokYol, ciktiKlasoru: path.isAbsolute(c) ? c : path.join(kokYol, c) });
          if (!y.ok) throw new Error(y.hata);
          const e = /\n(.+) \((.+)\)$/.exec(y.sonuc.trim()) || [];
          return { yol: e[1] || '', aciklama: e[2] || '' };
        } finally { fs.rmSync(g, { recursive: true, force: true }); }
      },
    };
    w.onDidReceiveMessage(async (m) => {
      if (m.t === 'hazir') return gonder();
      if (!Object.hasOwn(isle, m.t)) return;
      try { w.postMessage({ t: 'yanit', no: m.no, sonuc: await isle[m.t](m) }); } catch (e) { w.postMessage({ t: 'yanit', no: m.no, hata: e.message }); }
    });
    const izle = vscode.workspace.onDidChangeTextDocument((e) => { if (e.document.uri.toString() === belge.uri.toString() && belge.getText() !== son) gonder(); });
    panel.onDidDispose(() => izle.dispose());
    w.html = `<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src ${w.cspSource} 'unsafe-inline'; script-src 'nonce-${nonce}'">
<link rel="stylesheet" href="${u('duzenleyici.css')}"></head><body><div id="kok"></div><script nonce="${nonce}" src="${u('duzenleyici.js')}"></script></body></html>`;
  }
}
module.exports = { SvgDuzenle };
