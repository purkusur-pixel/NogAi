'use strict';
// Pencere düzeni: uygulamada tek ekran vardır, o da ajan ekranı. Dosyalar ajanın sağında, terminal altında açılır.
// Kod düzenleyicinin yan çubukları çekirdekte kapatılır (paket/derle.py > varsayilanlar).
const vscode = require('vscode');

// 1.14.1 ve öncesinde "klasik düzenleyici" açıldıysa kullanıcı ayarında kalan değerler.
const ESKI = {
  'workbench.activityBar.location': 'default', 'workbench.statusBar.visible': true, 'workbench.layoutControl.enabled': true,
  'window.commandCenter': true, 'breadcrumbs.enabled': true, 'window.menuBarVisibility': 'classic', 'workbench.editor.editorActionsLocation': 'default',
};
const SEKME = 'workbench.editor.showTabs';
const komut = (k, ...a) => vscode.commands.executeCommand(k, ...a).then(undefined, () => {});

class Duzen {
  constructor(o) { this.o = o; }
  /** Dosyaların açılacağı yer: ajanın sağı. */
  get yan() { return vscode.ViewColumn.Two; }

  async temizle() {
    const c = vscode.workspace.getConfiguration();
    for (const [k, v] of Object.entries(ESKI)) if (c.inspect(k)?.globalValue === v) await c.update(k, undefined, vscode.ConfigurationTarget.Global);
  }

  /** Yanda dosya açıkken kapatılabilsin diye sekmeleri gösterir; yalnız ajan ekranı varken gizler. */
  async sekmeler() {
    const bizim = vscode.window.tabGroups.all.every((g) => g.tabs.every((t) => /evren\.(yonetici|ayarlar)$/.test(t.input?.viewType || '')));
    const c = vscode.workspace.getConfiguration(), acik = c.inspect(SEKME)?.globalValue === 'multiple';
    if (acik === bizim) await c.update(SEKME, bizim ? undefined : 'multiple', vscode.ConfigurationTarget.Global);
  }

  async ajan() {
    await this.temizle();
    this.o.sohbet.yoneticiAc();
    await komut('workbench.action.closePanel');
  }

  terminal() { return komut('workbench.action.terminal.focus'); }
}
module.exports = { Duzen };
