'use strict';
// Sohbet arayüzünün eklenti tarafı: oturumlar, kuyruk, onaylar ve fark görünümü.
const vscode = require('vscode');
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { Ajan } = require('./ajan');
const { sayfa } = require('./web');
const { YONTEM } = require('./ekran');
const yerel = require('./yerel');
const turbo = require('./turbo');
const debug = require('./debug');
const { KALDIRILDI } = require('./ayar');

const RESIM = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif' };
const DIS = new Set(['.pdf', '.pptx', '.docx', '.xlsx', '.html', '.zip', '.mp4', '.mp3', '.wav']);

const ayniYol = (a, b) => (process.platform === 'win32' ? path.resolve(a || '').toLowerCase() === path.resolve(b || '').toLowerCase() : path.resolve(a || '') === path.resolve(b || ''));

class Sohbet {
  constructor(o) {
    this.o = o;
    this.klasor = path.join(o.depo, 'sohbetler');
    fs.mkdirSync(this.klasor, { recursive: true });
    this.gorunumler = new Set();
    this.onaylar = new Map();
    this.farkVerisi = new Map();
    this.kuyruk = [];
    this.kesici = null;
    this.turbo = false;   // yalnızca bellekte: dosyadan, skill'den veya modelden açılamaz, uygulama kapanınca söner
    this.farklar = { provideTextDocumentContent: (u) => { const f = this.farkVerisi.get(u.query.split('&')[0]); return (u.query.endsWith('&once') ? f?.once : f?.sonra) ?? ''; } };
    this.bos();
    this.kaldigi();
    this.projeler = [];
    this.projeBul();
  }

  // ---------------------------------------------------------------- projeler (klasörler)
  /** Başka projenin sohbeti seçilince o klasör açılır; pencere yenilenince seçilen sohbete dönülür. */
  kaldigi() {
    const d = this.o.context?.globalState, a = d?.get('acilacak');
    if (!a) return;
    d.update('acilacak', undefined);
    if (a.id && ayniYol(a.kok, this.o.kok()) && Date.now() - a.zaman < 120000) try { this.s = JSON.parse(fs.readFileSync(this.dosya(a.id), 'utf8')); } catch { /* silinmiş */ }
  }

  /** Daha önce açılan klasörler; sohbeti olan klasörlerle birlikte kenarda listelenir. */
  async projeBul() {
    const r = await Promise.resolve(vscode.commands.executeCommand('_workbench.getRecentlyOpened')).catch(() => null);
    this.projeler = (r?.workspaces || []).map((x) => x.folderUri).filter((u) => u?.scheme === 'file').map((u) => vscode.Uri.from(u).fsPath).slice(0, 15);
    this.durumGonder();
  }

  projeListe() {
    const l = [];
    for (const k of [this.o.kok(), ...this.projeler, ...this.liste().map((x) => x.kok)]) if (k && !l.some((x) => ayniYol(x, k))) l.push(k);
    const varMi = (k) => (this.klasorVar ??= new Map()).get(k) ?? (this.klasorVar.set(k, fs.existsSync(k)), this.klasorVar.get(k));
    return l.filter(varMi).slice(0, 30).map((kok, i) => ({ kok, ad: path.basename(kok) || kok, acik: i === 0 }));
  }

  async projeAc(kok, id) {
    if (id && (this.kesici || ayniYol(kok, this.o.kok()))) return this.mesaj({ t: 'ac', id });     // iş sürerken klasör değişmez, sohbet yalnızca okunur
    if (ayniYol(kok, this.o.kok())) return undefined;
    this.mesgulse();
    if (!this.projeListe().some((p) => ayniYol(p.kok, kok))) throw new Error('Bu klasör bulunamadı. Taşınmış veya silinmiş olabilir.');
    await this.o.context.globalState.update('acilacak', { kok, id, zaman: Date.now() });
    return vscode.commands.executeCommand('vscode.openFolder', vscode.Uri.file(kok), { forceReuseWindow: true });
  }

  bos() { this.bakilan = null; this.s = { id: crypto.randomUUID(), baslik: '', zaman: Date.now(), kok: '', mesajlar: [], ogeler: [], plan: [] }; this.izinli = new Set(); this.ekler = []; }

  // ---------------------------------------------------------------- görünümler
  yoneticiAc() {
    if (this.yonetici) return this.yonetici.reveal();
    const p = (this.yonetici = vscode.window.createWebviewPanel('evren.yonetici', 'Ajan ekranı', vscode.ViewColumn.One, { enableScripts: true, retainContextWhenHidden: true }));
    p.iconPath = vscode.Uri.joinPath(this.o.context.extensionUri, 'media', 'logo.svg');
    // Yanlışlıkla kapatılırsa kendiliğinden geri gelir.
    p.onDidDispose(() => { this.yonetici = null; setTimeout(() => { if (!this.yonetici) this.yoneticiAc(); }, 100); });
    this.bagla(p.webview, p, 'genis', ['ekran', 'telefon_rtc']);
  }

  bagla(w, sahip, sinif, ek) {
    w.options = { enableScripts: true, localResourceRoots: [vscode.Uri.joinPath(this.o.context.extensionUri, 'media')] };
    w.html = sayfa(w, this.o.context.extensionUri, 'sohbet', sinif, ek);
    this.gorunumler.add(w);
    sahip.onDidDispose(() => this.gorunumler.delete(w));
    w.onDidReceiveMessage((m) => this.mesaj(m, w).catch((e) => vscode.window.showErrorMessage(e.message)));
  }

  gonder(m, yalniz) {
    // Başka sohbet okunurken çalışan sohbetin parçaları ekrana karışmaz; dönülünce tamamı gelir.
    if (this.bakilan && ['oge', 'plan', 'kuyruk'].includes(m.t)) return m.t === 'oge' && this.gonder({ t: 'calisan', calisan: this.calisan() }, yalniz);
    for (const w of yalniz ? [yalniz] : this.gorunumler) w.postMessage(m);
    if (!yalniz) this.o.telefon?.yansit(m);
  }

  /** Başka sohbet okunurken arka planda süren iş. */
  calisan() { return this.bakilan && this.kesici ? { id: this.s.id, kok: this.s.kok, baslik: this.s.baslik, bekler: this.onaylar.size > 0 } : null; }

  async durumGonder(w) {
    const g = this.bakilan || this.s, a = this.o.ayarlar, s = a.saglayici();
    this.gonder({
      t: 'durum', s: { id: g.id, baslik: g.baslik, ogeler: g.ogeler, plan: g.plan || [] }, mesgul: !!this.kesici && !this.bakilan, calisan: this.calisan(), basladi: this.basladi || 0, kuyruk: this.bakilan ? [] : this.kuyruk.map((k) => k.metin),
      oturumlar: this.liste(), projeler: this.projeListe(), hazir: await a.hazirMi(), saglayici: s.ad, model: s.model, modeller: s.yerel ? s.modeller : ['otomatik', ...a.ozeller(s.id), ...s.modeller], yerel: !!s.yerel && !s.kaldirildi, yer: a.yerelde ? 'yerel' : 'api', kip: a.v.kip, onayKipi: a.v.onayKipi, calisma: a.v.calisma, turbo: this.turbo, yeniSurum: this.o.site.uygulama?.surum || '', yeniSkill: this.o.site.yenilik.guncelle.length + this.o.site.yenilik.yeni.length, guvenli: vscode.workspace.isTrusted,
      klasor: path.basename(this.o.kok()), skiller: this.o.skiller.etkinler().map((x) => ({ id: x.id, baslik: x.baslik, simge: x.simge })),
      ornekler: g.ogeler.length ? [] : this.o.skiller.etkinler().flatMap((x) => x.ornekler.map((o) => ({ ...o, kategori: o.kategori || x.baslik }))),
      telefon: this.o.telefon?.ozet() || { esli: false, bagli: false },
    }, w);
  }

  // ---------------------------------------------------------------- oturum dosyaları
  liste() {
    if (!this.ozet) {
      this.ozet = fs.readdirSync(this.klasor).filter((f) => /^[\w-]+\.json$/.test(f)).map((f) => {
        try { const j = JSON.parse(fs.readFileSync(path.join(this.klasor, f), 'utf8')); return this.ozetle(j); } catch { return null; }
      }).filter(Boolean);
    }
    return this.ozet.sort((a, b) => b.zaman - a.zaman).slice(0, 200).map(({ ara, ...x }) => x);
  }

  /** Kenar listesi ve arama için kısa kayıt; ara: yazışmanın aranabilir metni. */
  ozetle(j) { return { id: j.id, baslik: j.baslik, zaman: j.zaman, kok: j.kok, ara: (j.ogeler || []).filter((o) => o.tip === 'kullanici' || o.tip === 'ajan').map((o) => o.metin || '').join('\n').slice(0, 200000).toLocaleLowerCase('tr') }; }

  /** Sohbeti Markdown metnine çevirir. */
  markdown(s) {
    return [`# ${s.baslik || 'Sohbet'}`, new Date(s.zaman || Date.now()).toLocaleString('tr-TR', { dateStyle: 'long', timeStyle: 'short' }), ...(s.ogeler || []).map((o) => (o.tip === 'kullanici' ? `## Soru\n\n${o.metin}` : o.tip === 'ajan' ? `## Yanıt\n\n${o.metin}` : o.tip === 'arac' ? `> ${o.skill || o.ad}${o.ozet ? `: ${String(o.ozet).replace(/\s+/g, ' ')}` : ''}` : '')).filter((x) => x.trim())].join('\n\n') + '\n';
  }

  dosya(id) { if (!/^[\w-]{1,64}$/.test(id)) throw new Error('Geçersiz sohbet.'); return path.join(this.klasor, id + '.json'); }

  kaydet() {
    if (!this.s.mesajlar.length) return;
    this.s.zaman = Date.now();
    fs.writeFileSync(this.dosya(this.s.id), JSON.stringify(this.s));
    this.liste();
    this.ozet = [this.ozetle(this.s), ...this.ozet.filter((x) => x.id !== this.s.id)];
  }

  mesgulse() { if (this.kesici) throw new Error('Ajan çalışıyor. Önce durdurun veya bitmesini bekleyin.'); }
  yeni() { this.mesgulse(); this.bos(); this.durumGonder(); }

  // ---------------------------------------------------------------- arayüz mesajları
  async mesaj(m, w) {
    const a = this.o.ayarlar;
    switch (m.t) {
      case 'hazir': return this.durumGonder(w);
      case 'gonder': if (this.bakilan) throw new Error('Başka bir sohbette iş sürerken bu sohbet yalnızca okunur. İş bitince yazabilirsiniz.'); return this.al(String(m.metin || ''), m.ekler || []);
      case 'durdur': this.kuyruk = []; for (const o of this.onaylar.values()) o.coz({ izin: false, not: 'Durduruldu.' }); this.kesici?.abort(); return;
      case 'onay': return this.onaylar.get(m.id)?.coz({ izin: !!m.izin, hep: !!m.hep, not: String(m.not || '').slice(0, 4000) });
      case 'yeni': if (w && this.o.telefon) this.o.telefon.etkinKok = ''; return this.yeni();
      case 'projeAc': return this.projeAc(String(m.kok || ''), m.id && String(m.id));
      case 'ac':
        if (this.kesici) { this.bakilan = m.id === this.s.id ? null : JSON.parse(fs.readFileSync(this.dosya(m.id), 'utf8')); return this.durumGonder(); }
        this.s = JSON.parse(fs.readFileSync(this.dosya(m.id), 'utf8')); this.izinli = new Set(); this.ekler = []; return this.durumGonder();
      case 'sil': {
        if (this.kesici && m.id === this.s.id) this.mesgulse();
        if (!await vscode.window.showWarningMessage('Bu sohbet silinsin mi?', { modal: true }, 'Sil')) return;
        fs.rmSync(this.dosya(m.id), { force: true });
        fs.rmSync(path.join(this.o.depo, 'yerel', path.basename(m.id)), { recursive: true, force: true });
        this.ozet = null;
        if (m.id === this.bakilan?.id) this.bakilan = null;
        if (m.id === this.s.id) this.bos();
        return this.durumGonder();
      }
      case 'ara': {
        const q = String(m.metin || '').trim().toLocaleLowerCase('tr'); this.liste();
        return this.gonder({ t: 'bulunan', q: m.metin, l: this.ozet.filter((x) => x.baslik?.toLocaleLowerCase('tr').includes(q) || x.ara.includes(q)).map((x) => x.id) }, w);
      }
      case 'sohbetMenu': {
        const kayitli = fs.existsSync(this.dosya(m.id)), KIP = { planlama: 'Planlama: önce kısa plan yazar', onayli: 'Önce planı onayla', hizli: 'Hızlı: plan yazmaz' };
        const kipler = m.kipler ? [{ label: 'Çalışma biçimi', kind: vscode.QuickPickItemKind.Separator }, ...Object.entries(KIP).map(([k, l]) => ({ label: `$(${a.v.kip === k ? 'check' : 'blank'}) ${l}`, t: 'kip', deger: k }))] : [];
        const s = await vscode.window.showQuickPick([...(kayitli ? [{ label: '$(edit) Yeniden adlandır', t: 'adlandir' }, { label: '$(save) Markdown olarak kaydet', t: 'disaAktar' }, { label: '$(output) Bütün debug raporlarını tek dosyada indir', t: 'debugSohbet' }, { label: '$(trash) Sil', t: 'sil' }] : []), ...kipler], { placeHolder: 'Bu sohbetle ne yapılsın?' });
        if (!s) return;
        await this.mesaj({ t: s.t, id: m.id, deger: s.deger }, w);
        return s.t === 'kip' ? this.durumGonder() : undefined;
      }
      case 'adlandir': {
        const f = this.dosya(m.id), acik = [this.s, this.bakilan].find((x) => x?.id === m.id), s = acik || JSON.parse(fs.readFileSync(f, 'utf8'));
        const ad = (await vscode.window.showInputBox({ title: 'Sohbetin adı', value: s.baslik }))?.trim().slice(0, 120);
        if (!ad) return;
        s.baslik = ad; fs.writeFileSync(f, JSON.stringify(s)); this.ozet = null; return this.durumGonder();
      }
      case 'debugSohbet': {
        const s = m.id === this.s.id ? this.s : JSON.parse(fs.readFileSync(this.dosya(m.id), 'utf8'));
        const l = (s.ogeler || []).filter((x) => x.tip === 'debug').flatMap((x) => { try { return [debug.oku(this.o.depo, x.id)]; } catch { return []; } });
        return this.debugIndir(l.join('\n\n---\n\n'));
      }
      case 'disaAktar': {
        const s = m.id === this.s.id ? this.s : JSON.parse(fs.readFileSync(this.dosya(m.id), 'utf8')), ind = path.join(os.homedir(), 'Downloads');
        const u = await vscode.window.showSaveDialog({ title: 'Sohbeti kaydet', defaultUri: vscode.Uri.file(path.join(fs.existsSync(ind) ? ind : os.homedir(), `${(s.baslik || 'sohbet').replace(/[<>:"/\\|?*\n]+/g, ' ').trim().slice(0, 60)}.md`)), filters: { Markdown: ['md'] } });
        if (u) fs.writeFileSync(u.fsPath, this.markdown(s));
        return;
      }
      case 'kip': return a.kaydet({ kip: ['hizli', 'onayli'].includes(m.deger) ? m.deger : 'planlama' });
      case 'calisma': a.kaydet({ calisma: m.deger === 'kod' ? 'kod' : 'akademik' }); return this.durumGonder();
      case 'turbo': return this.turboYaz(!!m.acik);
      case 'turboGeriAl': {
        this.mesgulse();
        const { alinan, kalan } = turbo.geriAl(this.o.depo, String(m.id)), i = this.s.ogeler.findIndex((x) => x.tip === 'turbo' && x.id === m.id);
        if (i >= 0) { this.s.ogeler[i] = { ...this.s.ogeler[i], geriAlindi: true, kalan }; this.gonder({ t: 'oge', i, oge: this.s.ogeler[i] }); }
        this.s.mesajlar.push({ role: 'user', content: `(Bilgi: Son turdaki dosya değişikliklerini geri aldım: ${alinan.slice(0, 50).join(', ')}.${kalan.length ? ` Geri alınmayanlar: ${kalan.slice(0, 50).join(', ')}.` : ''})` });
        return this.kaydet();
      }
      case 'model': return a.saglayiciKaydet(a.v.saglayici, { model: String(m.deger) });
      case 'yer': {
        this.mesgulse();
        const hazir = await this.o.panel.yerSec(m.deger === 'yerel' ? 'yerel' : 'api');
        await this.durumGonder();
        return hazir || this.o.panel.goster('model', { yer: m.deger === 'yerel' ? 'yerel' : 'api' });
      }
      case 'ayarlar': return /^skill:/.test(m.bolum || '') ? this.o.panel.goster('skiller', { skill: m.bolum.slice(6) }) : this.o.panel.goster(m.bolum || 'model', { ...(m.yer && { yer: m.yer }), ...(m.paketler && { paketler: true }) });
      case 'skillEkle': return this.o.panel.goster('skiller', { ekle: true });
      case 'yonetici': return this.o.duzen.ajan();
      case 'cagir': {
        if (!Object.hasOwn(YONTEM, m.ad)) return;
        let y;
        try { y = { sonuc: (await YONTEM[m.ad].call(this.o, m.veri || {})) ?? null }; } catch (e) { y = { hata: e.message }; }
        return w.postMessage({ t: 'yanit', no: m.no, ...y });
      }
      case 'dosyaSec': {
        const l = await vscode.window.showOpenDialog({ canSelectMany: true, openLabel: 'Ekle', defaultUri: vscode.Uri.file(this.o.kok()) });
        return l && this.gonder({ t: 'ekler', ekler: l.map((u) => ({ yol: u.fsPath, ad: path.basename(u.fsPath) })) }, w);
      }
      case 'dosyaAc': return this.dosyaAc(String(m.yol), !!m.dis);
      case 'klasorde': return vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(String(m.yol)));
      case 'fark': return this.farkAc(m.id);
      case 'geriAl': return this.geriAl(m.id);
      case 'debug': return this.debugIndir(debug.oku(this.o.depo, m.id));
      case 'baglanti': if (/^https?:\/\//.test(m.adres)) return vscode.env.openExternal(vscode.Uri.parse(m.adres)); return;
      case 'yerlestir': {
        const e = vscode.window.activeTextEditor || vscode.window.visibleTextEditors[0];
        if (!e) throw new Error('Önce düzenleyicide bir dosya açın.');
        return e.edit((x) => x.replace(e.selection, m.metin));
      }
      case 'taslak': return this.o.telefon?.taslakYay(m.metin);
      case 'telefonKopar': {
        if (!this.o.telefon?.anahtar) return;
        const onay = await vscode.window.showWarningMessage(
          'Telefon eşleşmesi koparılsın mı?',
          { modal: true, detail: '256-bit telefon anahtarı bu bilgisayardan kalıcı olarak silinir ve aktif telefon bağlantısı anında kesilir. Kendi eşleşmeniz değilse hemen koparın.' },
          'Bağlantıyı Kopar'
        );
        if (onay === 'Bağlantıyı Kopar') await this.o.telefon.kopar();
        return;
      }
      case 'rtcTeklif':
      case 'rtcIceYerel':
      case 'rtcAcildi':
      case 'rtcKapandi':
      case 'rtcVeri':
        return this.o.telefon?.rtcOlay(m);
    }
  }

  async debugIndir(metin) {
    if (!metin) throw new Error('Henüz kaydedilmiş bir çalışma yok.');
    const ind = path.join(os.homedir(), 'Downloads'), taban = fs.existsSync(ind) ? ind : os.homedir();
    let ad = 'debug.md';
    for (let i = 2; fs.existsSync(path.join(taban, ad)); i++) ad = `debug-${i}.md`;
    const u = await vscode.window.showSaveDialog({ title: 'Çalışma raporunu kaydet', defaultUri: vscode.Uri.file(path.join(taban, ad)), filters: { Markdown: ['md'] } });
    if (!u) return '';
    fs.writeFileSync(u.fsPath, metin);
    vscode.window.showInformationMessage(`Rapor kaydedildi: ${u.fsPath}`, 'Klasörde göster').then((s) => s && vscode.commands.executeCommand('revealFileInOS', u));
    return `Kaydedildi: ${u.fsPath}`;
  }

  /** Rapora yanlışlıkla sızmaması için bilinen bütün anahtar değerleri. */
  async gizliler() {
    const a = this.o.ayarlar;
    return (await Promise.all([...a.idler().map((id) => a.anahtar(id)), ...(this.o.depolar?.v.hesaplar || []).map((h) => this.o.depolar.anahtar(h.id)), ...this.o.skiller.liste.flatMap((s) => (s.ayarlar || []).filter((x) => x.gizli).map((x) => a.skillGizli(s.id, x.ad)))])).filter(Boolean).flatMap((g) => {
      if (!g.startsWith('{')) return [g];      // birden çok bağlantıyı JSON olarak tutan ayar: içindeki parolalar ayrı ayrı da gizlenir
      try { return [g, ...Object.values(JSON.parse(g)).map((k) => k?.parola).filter(Boolean)]; } catch { return [g]; }
    });
  }

  async debugBasla(ekler) {
    const a = this.o.ayarlar, s = a.saglayici();
    if (!a.v.debug) return null;
    try {
      return new debug.Kayit({ depo: this.o.depo, gizliler: await this.gizliler(), bilgi: { surum: this.o.context.extension.packageJSON.version, saglayici: s.ad, model: s.model, kip: a.v.kip, calisma: a.v.calisma, turbo: this.turbo, ekler: ekler.map((e) => path.extname(e.yol).toLowerCase() || 'uzantısız') } });
    } catch { return null; }
  }

  async turboYaz(acik) {
    if (acik && !this.turbo) {
      const s = await vscode.window.showWarningMessage('Turbo modu açılsın mı?', { modal: true, detail: `Ajan "${path.basename(this.o.kok())}" klasöründe dosya değiştirir, komut ve açık skill'leri çalıştırır; tek tek sormaz.\n\nYine sorulur: yedeği alınamayan silme, klasör dışı, internete gönderme ve yayımlama, ücretli servis, sistem değişikliği, ekranda tıklama ve yazma, tanınmayan eklenti.\n\nBu denetim bilinen riskleri yakalar, tam koruma değildir: ajanın yazıp çalıştırdığı bir program sizin yetkinizle çalışır. Her turdan önce klasör yedeklenir ve değişiklikler tek düğmeyle geri alınır. Uygulama kapanınca Turbo kapanır.` }, 'Turbo aç');
      if (s !== 'Turbo aç') return this.durumGonder();
    }
    this.turbo = acik;
    // İş sürerken açılınca da geçerli olsun: yedek o anda alınır, bekleyen onaylar kendiliğinden geçer.
    if (acik && this.yedekAl) this.yedekAl();
    acik = this.turbo;
    if (acik) for (const [id, o] of [...this.onaylar]) if (o.risk === '') { this.onaylar.delete(id); o.coz({ izin: true }); }
    this.gonder({ t: 'turbo', acik });
  }

  dosyaAc(yol, dis) {
    yol = path.resolve(this.o.kok(), yol);
    if (!fs.existsSync(yol)) throw new Error('Dosya artık burada değil: ' + yol);
    const u = vscode.Uri.file(yol);
    if (dis) return vscode.env.openExternal(u);
    if (!DIS.has(path.extname(yol).toLowerCase()) && this.yonetici) return this.gonder({ t: 'onizle', yol }, this.yonetici.webview);
    return DIS.has(path.extname(yol).toLowerCase()) ? vscode.env.openExternal(u) : vscode.commands.executeCommand('vscode.open', u, this.o.duzen.yan);
  }

  async farkAc(id) {
    const f = this.farkVerisi.get(id);
    if (!f) throw new Error('Bu değişikliğin farkı artık bellekte değil.');
    const u = (y) => vscode.Uri.file(f.yol).with({ scheme: 'evren-fark', query: `${id}&${y}` });
    return vscode.commands.executeCommand('vscode.diff', u('once'), u('sonra'), `${path.basename(f.yol)} (önce ↔ sonra)`, { preview: true, viewColumn: this.o.duzen.yan });
  }

  geriAl(id) {
    if (this.bakilan) throw new Error('İş sürerken bu sohbet yalnızca okunur. İş bitince geri alabilirsiniz.');
    const f = this.farkVerisi.get(id);
    if (!f) throw new Error('Geri alma bilgisi artık bellekte değil.');
    if (!fs.existsSync(f.yol) || fs.readFileSync(f.yol, 'utf8') !== f.sonra) throw new Error('Dosya sonradan değişmiş, geri alınmadı.');
    if (f.once === null) fs.rmSync(f.yol); else fs.writeFileSync(f.yol, f.once);
    const i = this.s.ogeler.findIndex((x) => x.farkId === id);
    if (i >= 0) { this.s.ogeler[i] = { ...this.s.ogeler[i], uygulandi: false, geriAlindi: true }; this.gonder({ t: 'oge', i, oge: this.s.ogeler[i] }); }
    this.s.mesajlar.push({ role: 'user', content: `(Bilgi: ${path.basename(f.yol)} dosyasındaki değişikliği geri aldım.)` });
    this.kaydet();
  }

  // ---------------------------------------------------------------- ajan
  async al(metin, ekler) {
    if (!metin.trim() && !ekler.length) return;
    if (!await this.o.ayarlar.hazirMi()) { this.o.panel.goster('model'); throw new Error(this.o.ayarlar.saglayici().kaldirildi ? KALDIRILDI : this.o.ayarlar.saglayici().yerel ? 'Seçtiğiniz program kurulu değil veya oturumu kapalı. Açılan sayfadaki adımları izleyin.' : 'Önce API anahtarınızı girin.'); }
    if (!vscode.workspace.isTrusted) { vscode.commands.executeCommand('workbench.trust.manage'); throw new Error('Ajan dosya değiştirip komut çalıştırabildiği için yalnızca güvendiğiniz klasörde çalışır. Açılan sayfada bu klasöre güvenin.'); }
    if (this.kesici) { this.kuyruk.push({ metin, ekler }); return this.gonder({ t: 'kuyruk', kuyruk: this.kuyruk.map((k) => k.metin) }); }
    if (!await this.harcamaOnayi()) return;
    this.kesici = new AbortController();
    this.basladi = Date.now();
    try {
      for (let is = { metin, ekler }; is; is = this.kesici.signal.aborted ? null : this.kuyruk.shift()) await this.tur(is, this.kesici.signal);
    } finally {
      this.kesici = null; this.kuyruk = [];
      if (this.bakilan) {                    // okunan sohbet artık yazılabilir; biten işe tek düğmeyle dönülür
        const { id, baslik } = this.s;
        this.s = this.bakilan; this.bakilan = null; this.izinli = new Set(); this.ekler = [];
        vscode.window.showInformationMessage(`"${baslik}" sohbetindeki iş bitti.`, 'Sohbeti aç').then((x) => x && this.mesaj({ t: 'ac', id })).catch(() => {});
      }
      this.durumGonder();
    }
  }

  /** Günlük sınır aşıldıysa veya yerel program ücretli API anahtarıyla çalışıyorsa kullanıcıya sorar. */
  async harcamaOnayi() {
    const a = this.o.ayarlar, s = a.saglayici(), sor = async (m, detail) => (await vscode.window.showWarningMessage(m, { modal: true, detail }, 'Devam et')) === 'Devam et';
    if (!await this.sinirda()) return false;
    if (s.yerel && !s.ucretliOnay && (await yerel.durum(s.id, s.program)).ucretli) {
      if (!await sor(`${s.ad} aboneliğinizle değil API anahtarıyla oturum açmış.`, 'Kullanım API hesabınızdan ücretlendirilir. Aboneliğinizi kullanmak için programda çıkış yapıp hesabınızla yeniden giriş yapın.')) return false;
      a.saglayiciKaydet(s.id, { ucretliOnay: true });
    }
    return true;
  }

  /** Günlük sınır; uzun turda her adımda da bakılır. */
  async sinirda() {
    const a = this.o.ayarlar, sinir = a.v.gunlukSinir;
    if (!sinir || a.yerelde || a.bugunAna() < sinir || this.sinirGun === a.gun()) return true;
    if ((await vscode.window.showWarningMessage('Günlük kullanım sınırınıza ulaştınız.', { modal: true, detail: `Bugün ana modelde ${a.bugunAna().toLocaleString('tr-TR')} token kullanıldı. Devam ederseniz bugün bir daha sorulmaz.` }, 'Devam et')) !== 'Devam et') return false;
    this.sinirGun = a.gun();
    return true;
  }

  oge(o) {
    let i = this.s.ogeler.indexOf(o);
    if (i < 0) i = this.s.ogeler.push(o) - 1;
    (this.bekleyen ??= new Set()).add(i);
    this.zaman ??= setTimeout(() => {      // akışta saniyede en çok ~25 güncelleme
      this.zaman = null;
      for (const k of this.bekleyen) if (this.s.ogeler[k]) this.gonder({ t: 'oge', i: k, oge: this.s.ogeler[k] });
      this.bekleyen.clear();
    }, 40);
  }

  async gorselOkur() { const s = this.o.ayarlar.saglayici(); return !s.yerel && (await this.o.ayarlar.baglanti()).gorsel; }

  async tur({ metin, ekler }, sinyal) {
    const s = this.s;
    // Telefondan başka projenin sohbeti açıldıysa o klasörde çalış; aksi halde PC'de açık klasör.
    const tk = this.o.telefon?.etkinKok;
    const kok = (tk && fs.existsSync(tk) && (!s.kok || ayniYol(s.kok, tk))) ? tk : this.o.kok();
    s.kok = kok;
    if (!s.baslik) s.baslik = (metin.trim().split('\n')[0] || ekler[0]?.ad || 'Sohbet').slice(0, 60);
    s.ogeler.push({ tip: 'kullanici', metin, ekler: ekler.map((e) => e.ad) });
    this.durumGonder();
    let tam = metin;
    const digerleri = [], gorseller = [];
    for (const e of ekler) {
      const tur = RESIM[path.extname(e.yol).toLowerCase()];
      if (tur && (await this.gorselOkur()) && fs.statSync(e.yol).size < 8e6) gorseller.push({ type: 'image_url', image_url: { url: `data:${tur};base64,${fs.readFileSync(e.yol).toString('base64')}` } });
      digerleri.push(e.yol);
    }
    const acik = vscode.window.activeTextEditor?.document;
    if (digerleri.length) tam += `\n\n[Eklenen dosyalar]\n${digerleri.join('\n')}`;
    else if (acik?.uri.scheme === 'file' && acik.uri.fsPath.startsWith(kok)) tam += `\n\n[Düzenleyicide açık dosya: ${path.relative(kok, acik.uri.fsPath)}]`;
    s.mesajlar.push({ role: 'user', content: gorseller.length ? [{ type: 'text', text: tam }, ...gorseller] : tam });
    this.ekler = [...this.ekler, ...digerleri];
    this.kaydet(); this.durumGonder();      // yeni sohbet hemen listede görünsün
    let yedek = null;
    this.yedekAl = () => { if (!yedek) try { yedek = new turbo.Yedek(this.o.depo, kok).al(); } catch (e) { this.turbo = false; this.gonder({ t: 'turbo', acik: false }); this.oge({ tip: 'bilgi', metin: `Turbo kapatıldı, işlemler sorulacak. ${e.message}` }); } };
    if (this.turbo) this.yedekAl();
    const rapor = await this.debugBasla(ekler), bas = Date.now();
    let sonuc = 'tamamlandı';
    const harcama = new Map();
    const kullanim = (ad, model, k, ana) => {
      this.o.ayarlar.kullanimEkle(ad, model, k, ana);
      rapor?.model(`${ad}${model ? ` · ${model}` : ''}`, k);
      const n = `${ad}${model ? ` · ${model}` : ''}`, x = harcama.get(n) || { ad: n, ana: !!ana, girdi: 0, onbellek: 0, cikti: 0 };
      for (const t of ['girdi', 'onbellek', 'cikti']) x[t] += Number(k[t]) || 0;
      harcama.set(n, x);
    };
    const ajan = new Ajan({
      ...this.o, kok, izinliAraclar: this.izinli, ekler: this.ekler,
      kopru: {
        oge: (o) => { this.oge(o); if (o.tip === 'hata') { rapor?.not('hata', o.metin); sonuc = 'yarım kaldı'; } }, debug: rapor, kullanim, turbo: () => this.turbo && !!yedek, yedekle: (l) => !!yedek?.kapsa(l), sinirda: () => this.sinirda(),
        plan: (p) => { s.plan = p; rapor?.planYaz(p); this.gonder({ t: 'plan', plan: p }); },
        onay: (oge, istek) => new Promise((r) => {
          const id = (oge.onay.id = crypto.randomUUID());
          this.onaylar.set(id, { risk: istek.risk, coz: (y) => { this.onaylar.delete(id); r(y); } });
          this.oge(oge);
        }),
        farkKaydet: (yol, once, sonra) => { const id = crypto.randomUUID(); this.farkVerisi.set(id, { yol, once, sonra }); if (this.farkVerisi.size > 200) this.farkVerisi.delete(this.farkVerisi.keys().next().value); return id; },
        eklentiKur: (id) => this.o.eklentiKur(id),
        eklentiVar: (id) => !!vscode.extensions.getExtension(id),
        skillInceleme: (t) => this.o.panel.goster('skiller', { taslak: t }),
      },
    });
    try {
      const sag = this.o.ayarlar.saglayici();
      if (sag.yerel) {
        const d = await yerel.durum(sag.id, sag.program);
        const k = await yerel.tur({ id: sag.id, ajan, mesajlar: s.mesajlar, sinyal, baglam: (s.yerel ||= {}), klasor: path.join(this.o.depo, 'yerel', s.id), program: d.program, model: sag.model, ad: sag.ad });
        rapor?.adim({ tur: 'model', ad: `${sag.ad}${sag.model ? ` · ${sag.model}` : ''} (araçlar dışındaki süre)`, ms: Math.max(0, Date.now() - bas - rapor.adimlar.filter((x) => !x.alt).reduce((t, x) => t + x.ms + (x.bekleme || 0), 0)), durum: 'bitti' });
        if (k) kullanim(sag.ad.replace(/ \(.*/, ''), sag.model, k, true);
      } else await ajan.tur(s.mesajlar, sinyal);
    } catch (e) {
      const durdu = e.name === 'AbortError' || sinyal.aborted;
      sonuc = durdu ? 'siz durdurdunuz' : 'hata ile bitti';
      if (!durdu) rapor?.not('hata', e.message);
      this.oge(e.name === 'AbortError' || sinyal.aborted ? { tip: 'bilgi', metin: 'Durduruldu.' } : { tip: 'hata', metin: e.message, ayar: e.sartlar || e.durum === 401 || e.durum === 404 });
    }
    this.yedekAl = null;
    if (yedek) try {
      const l = yedek.farklar(), n = s.ogeler.filter((x) => x.turbo).length;
      if (l.length || n) this.oge({ tip: 'turbo', id: yedek.id, islem: n, toplam: l.length, l: l.slice(0, 200), eksik: yedek.eksik.length });
      for (const x of s.ogeler) delete x.turbo;
      if (!l.length) yedek.birak();
    } catch (e) { this.oge({ tip: 'hata', metin: `Değişiklik listesi çıkarılamadı: ${e.message}` }); }
    if ([...harcama.values()].some((x) => x.girdi + x.cikti + x.onbellek)) this.oge({ tip: 'kullanim', l: [...harcama.values()] });
    if (rapor) this.oge({ tip: 'debug', id: rapor.bitir(sonuc), sure: Date.now() - bas, hata: rapor.adimlar.filter((x) => x.durum === 'hata').length });
    this.kaydet();
  }
}

module.exports = { Sohbet };
