'use strict';
const vscode = require('vscode');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { Ayarlar, KALDIRILDI } = require('./lib/ayar');
const { Python, WIN, yollariEkle } = require('./lib/python');
const { Skiller } = require('./lib/skill');
const { Rag } = require('./lib/rag');
const { Sohbet } = require('./lib/sohbet');
const { Site } = require('./lib/site');
const { SvgDuzenle } = require('./lib/svgduzenle');
const { Duzen } = require('./lib/duzen');
const { AyarPaneli } = require('./lib/ayarpanel');
const { GorselModel } = require('./lib/gorselmodel');
const { Git } = require('./lib/git');
const { Depolar } = require('./lib/depo');
const llm = require('./lib/llm');
const masaustu = require('./lib/masaustupanel');
const antigravity = require('./lib/antigravitypanel');
const { TelefonSenkron } = require('./lib/telefon');

async function activate(context) {
  const depo = context.globalStorageUri.fsPath;
  // Mac'te Python uygulama paketinin Contents/Resources klasöründedir.
  const uygulama = process.platform === 'darwin' ? path.dirname(vscode.env.appRoot) : path.dirname(vscode.env.appRoot.replace(/[\\/]app$/, ''));
  yollariEkle();
  const yerel = WIN && process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, 'EvrenStudio') : depo;
  const ayarlar = new Ayarlar(depo, context.secrets);
  const python = new Python(ayarlar, uygulama);
  const skiller = new Skiller({ ayarlar, python, hazirKlasor: path.join(context.extensionPath, 'skills'), klasor: path.join(depo, 'skills'), guncelKlasor: path.join(depo, 'skills-guncel'), kutuphaneler: path.join(yerel, 'kutuphaneler'), belgeKlasoru: path.join(depo, 'belgeler') });
  // 1.1.0'daki gorsel-uret yerini gorsel-video-uret'e bıraktı; girilmiş Cloudflare bilgileri taşınır.
  const eskiCf = ayarlar.skillAyar('gorsel-uret').ayarlar?.CF_ACCOUNT_ID, yeniCf = ayarlar.skillAyar('gorsel-video-uret').ayarlar || {};
  if (eskiCf && !yeniCf.CF_ACCOUNT_ID) {
    ayarlar.skillAyarYaz('gorsel-video-uret', { ayarlar: { ...yeniCf, CF_ACCOUNT_ID: eskiCf } });
    const g = await ayarlar.skillGizli('gorsel-uret', 'CF_API_TOKEN');
    if (g) await ayarlar.skillGizliYaz('gorsel-video-uret', 'CF_API_TOKEN', g);
  }
  const rag = new Rag({ ayarlar, python, klasor: path.join(depo, 'belgeler'), ortam: path.join(yerel, 'rag'), gomulu: path.join(uygulama, 'rag') });
  const depolar = new Depolar({ ayarlar, git: new Git(path.join(yerel, 'git')) });
  const kok = () => {
    const k = vscode.workspace.workspaceFolders?.[0]?.uri;
    if (k?.scheme === 'file') return k.fsPath;
    // 1.15.0 ve öncesinde varsayılan çalışma klasörü ~/Evren idi; varsa onunla sürer.
    const eski = path.join(os.homedir(), 'Evren'), v = fs.existsSync(eski) ? eski : path.join(os.homedir(), 'NogAi');
    fs.mkdirSync(v, { recursive: true });
    return v;
  };
  const o = { context, ayarlar, python, skiller, rag, kok, depo, depolar };
  const panel = (o.panel = new AyarPaneli(o));
  const sohbet = (o.sohbet = new Sohbet(o));
  // Yeni sürüm ilk açıldığında notlar bir kez gösterilir; ilk kurulumda gösterilmez.
  const surum = context.extension.packageJSON.version;
  if (context.globalState.get('notSurumu') !== surum) {
    context.globalState.update('notSurumu', surum);
    if (!ayarlar.ilk) vscode.window.showInformationMessage(`NogAi Studio ${surum} kuruldu.`, 'Yenilikleri gör').then((x) => x && panel.goster('guncelleme'));
  }
  const site = (o.site = new Site({ ayarlar, surum: context.extension.packageJSON.version, uygulamaKoku: vscode.env.appRoot, eklentiKoku: context.extensionPath, depolar }));
  o.guncelle = async () => {
    const u = site.uygulama;
    if (!u) throw new Error('Yeni sürüm yok.');
    const artimli = !!u.fark;
    if (await vscode.window.showInformationMessage(`NogAi Studio ${u.surum} kurulsun mu?`, { modal: true, detail: `${u.notlar ? u.notlar + '\n\n' : ''}${artimli ? 'Yalnızca değişen dosyalar yerinde güncellenir; tüm proje silinip yeniden yüklenmez. ' : u.kucuk ? 'Yalnızca değişen dosyalar iner. ' : ''}İndirilen dosya doğrulanır ve yeni sürüm etkinleşir. Ayarlarınız, anahtarlarınız, sohbetleriniz ve skill\'leriniz korunur.` }, 'Güncelleme al') !== 'Güncelleme al') return;
    await vscode.window.withProgress({ location: vscode.ProgressLocation.Notification, cancellable: true, title: `NogAi Studio ${u.surum} güncelleniyor` }, async (pr, iptal) => {
      const k = new AbortController(); iptal.onCancellationRequested(() => k.abort());
      let son = 0;
      const ilerle = (n, boy) => { const y = boy ? (n / boy) * 100 : 0; if (y - son >= 1) { pr.report({ increment: y - son, message: `%${Math.round(y)}` }); son = y; } };
      if (artimli) {
        const res = await site.artimliGuncelle(ilerle, k.signal).catch((e) => { if (k.signal.aborted) return null; if (!u.dosya) throw e; return null; });
        if (k.signal.aborted) return;
        if (res?.artimli) {
          vscode.window.showInformationMessage(`NogAi Studio ${u.surum} hazır: yalnızca ${res.degisen} değişen dosya güncellendi (${res.atlanan} dosya yerinde kaldı). Pencere yenileniyor…`);
          setTimeout(() => vscode.commands.executeCommand('workbench.action.reloadWindow'), 1200);
          return;
        }
      }
      son = 0;
      const f = await site.guncellemeIndir(ilerle, k.signal).catch((e) => { if (!k.signal.aborted) throw e; });
      if (!f) return;
      pr.report({ message: 'Kuruluyor' }); await site.kur(f); vscode.commands.executeCommand('workbench.action.quit');
    });
  };
  const duzen = (o.duzen = new Duzen(o));
  o.ciktiKlasoru = () => { const c = ayarlar.v.ciktiKlasoru || 'ciktilar'; return path.isAbsolute(c) ? c : path.join(kok(), c); };
  o.gorsel = new GorselModel({ ayarlar, python, llm, klasor: path.join(yerel, 'gorsel'), cikti: () => o.ciktiKlasoru() });
  context.subscriptions.push({ dispose: () => { o.gorsel.durdurIs(); return o.gorsel.kapat(); } });
  o.masaustu = masaustu.kur(o);
  context.subscriptions.push({ dispose: () => o.masaustu.durdur() });
  if (ayarlar.v.masaustu?.acik) o.masaustu.baslat().catch((e) => vscode.window.showErrorMessage(`Claude Desktop bağlantısı açılamadı: ${e.message}`));
  o.antigravity = antigravity.kur(o);
  context.subscriptions.push({ dispose: () => o.antigravity.durdur() });
  if (ayarlar.v.antigravity?.acik !== false) o.antigravity.baslat().catch((e) => vscode.window.showErrorMessage(`Antigravity MCP köprüsü açılamadı: ${e.message}`));
  o.telefon = new TelefonSenkron(o);
  context.subscriptions.push({ dispose: () => o.telefon.dispose() });
  o.telefon.baslat().catch(() => {});
  o.eklentiKur = async (kimlik) => {
    try { await vscode.commands.executeCommand('workbench.extensions.installExtension', kimlik); } catch (e) { throw new Error(`${kimlik} kurulamadı: ${e.message}`); }
  };

  const dene = (fn) => async (...a) => { try { return await fn(...a); } catch (e) { vscode.window.showErrorMessage(e.message); } };
  const komut = (ad, fn) => context.subscriptions.push(vscode.commands.registerCommand('evren.' + ad, dene(fn)));

  const koleksiyonSec = async () => {
    const { koleksiyonlar } = await rag.istek('liste');
    const yeni = '$(add) Yeni koleksiyon';
    const s = await vscode.window.showQuickPick([...koleksiyonlar.map((k) => k.ad), yeni], { placeHolder: 'Hangi koleksiyona eklensin?' });
    return s === yeni ? vscode.window.showInputBox({ prompt: 'Koleksiyon adı', placeHolder: 'ör. ders notları' }) : s;
  };
  const belgeEkle = async (uri, secilenler) => {
    if (rag.motor === 'kapali') throw new Error('Belge arama kapalı. Ayarlar > Belgeler bölümünden açın.');
    const dosyalar = uri instanceof vscode.Uri ? (secilenler?.length ? secilenler : [uri])
      : await vscode.window.showOpenDialog({ canSelectMany: true, openLabel: 'Ekle', title: 'Koleksiyona eklenecek belgeler' });
    if (!dosyalar?.length) return;
    const koleksiyon = await koleksiyonSec();
    if (!koleksiyon) return;
    const kesici = new AbortController();
    await vscode.window.withProgress({ location: vscode.ProgressLocation.Notification, cancellable: true, title: 'Belgeler ekleniyor' }, async (pr, iptal) => {
      iptal.onCancellationRequested(() => kesici.abort());
      const hatalar = [];
      for (const d of dosyalar) {
        if (kesici.signal.aborted) break;
        pr.report({ message: path.basename(d.fsPath), increment: 100 / dosyalar.length });
        try {
          const y = await rag.istek('ekle', { koleksiyon, dosya: d.fsPath }, { sinyal: kesici.signal });
          if (/Uyarı:/.test(y.sonuc)) vscode.window.showWarningMessage(y.sonuc);
        } catch (e) { hatalar.push(`${path.basename(d.fsPath)}: ${e.message}`); }
      }
      if (hatalar.length) vscode.window.showErrorMessage('Eklenemeyen belgeler: ' + hatalar.join(' | '));
    });
  };
  komut('ayarlar', (b) => panel.goster(typeof b === 'string' ? b : 'model'));
  komut('skillEkle', () => panel.goster('skiller', { ekle: true }));
  komut('skilleDonustur', (uri, l) => panel.donustur((l?.length ? l : [uri || vscode.window.activeTextEditor?.document.uri]).filter(Boolean).map((u) => u.fsPath)));
  komut('skillKur', (uri) => panel.iceAktar(uri.fsPath));
  komut('belgeEkle', belgeEkle);
  komut('yeniSohbet', () => { sohbet.yeni(); sohbet.yoneticiAc(); });
  komut('yonetici', () => duzen.ajan());
  komut('secimiEkle', async () => {
    const e = vscode.window.activeTextEditor;
    sohbet.yoneticiAc();
    if (e && !e.selection.isEmpty) {
      const a = vscode.workspace.asRelativePath(e.document.uri);
      sohbet.gonder({ t: 'alinti', metin: `${a} (${e.selection.start.line + 1}-${e.selection.end.line + 1}):\n\`\`\`${e.document.languageId}\n${e.document.getText(e.selection)}\n\`\`\`\n` });
    } else sohbet.gonder({ t: 'odak' });
  });

  context.subscriptions.push(
    // Çift tıklanan .evrenskill paketi düzenleyicide açılmak yerine kurulum ekranına gider.
    vscode.window.registerCustomEditorProvider('evren.paket', {
      openCustomDocument: (uri) => ({ uri, dispose() {} }),
      resolveCustomEditor: (belge, p) => { p.webview.html = ''; setTimeout(() => { p.dispose(); dene(() => panel.iceAktar(belge.uri.fsPath))(); }, 0); },
    }),
    vscode.window.registerCustomEditorProvider('evren.svg', new SvgDuzenle(o), { webviewOptions: { retainContextWhenHidden: true } }),
    vscode.workspace.registerTextDocumentContentProvider('evren-fark', sohbet.farklar),
    ayarlar.degisince(() => { skiller.etkinler(); sohbet.durumGonder(); panel.tazele(); }));

  if (ayarlar.saglayici().kaldirildi) vscode.window.showWarningMessage(KALDIRILDI, 'Model seç', 'Claude Desktop').then((x) => x && panel.goster(x === 'Model seç' ? 'model' : 'masaustu'));

  duzen.ajan();
  // Açılıştan biraz sonra ve uygulama açık kaldıkça altı saatte bir yeni sürüme bakılır.
  const denetle = async () => {
    await site.denetle().catch(() => {});
    const { yeni, guncelle } = await site.skillYenilik(skiller.liste);
    sohbet.durumGonder();
    // Aynı liste için bir kez sorulur; kullanıcı kapattıysa yalnızca kenardaki sayı kalır.
    const imza = [...guncelle, ...yeni].map((p) => `${p.id}@${p.surum}`).sort().join(' ');
    if (!imza || context.globalState.get('skillImza') === imza) return;
    context.globalState.update('skillImza', imza);
    const say = [guncelle.length && `${guncelle.length} skill güncellemesi`, yeni.length && `${yeni.length} yeni skill`].filter(Boolean).join(' ve ');
    const x = await vscode.window.showInformationMessage(`GitHub'da ${say} var: ${[...guncelle, ...yeni].slice(0, 3).map((p) => p.baslik).join(', ')}${guncelle.length + yeni.length > 3 ? '…' : ''}`, 'Göster', ...(guncelle.length ? ['Hepsini güncelle'] : []));
    if (x) panel.goster('skiller', { paketler: true });
    if (x === 'Hepsini güncelle') await dene(() => panel.cagir('paketHepsi'))();
  };
  // Uygulamanın yeri değiştiyse kullanıcının açtığı günlük haber görevi yeni yeri göstersin.
  const haber = skiller.liste.find((s) => s.id === 'haber-tara' && s.hazir);
  if (haber && context.globalState.get('gorevYeri') !== context.extensionPath) skiller.calistir(haber, { ad: 'gorev_tasi', dosya: 'scripts/haber.py', fonksiyon: 'gorev_tasi' }, {}, { calismaKlasoru: depo, ciktiKlasoru: depo, sure: 60000 })
    .then((r) => r.ok && context.globalState.update('gorevYeri', context.extensionPath)).catch(() => {});
  const bak = setTimeout(denetle, 8000), surekli = setInterval(denetle, 6 * 3600e3);
  context.subscriptions.push({ dispose: () => { clearTimeout(bak); clearInterval(surekli); } }, vscode.workspace.onDidGrantWorkspaceTrust(() => { sohbet.durumGonder(); duzen.ajan(); }), vscode.window.tabGroups.onDidChangeTabs(() => duzen.sekmeler()));
  return process.env.EVREN_TEST ? o : undefined;
}

module.exports = { activate, deactivate() {} };
