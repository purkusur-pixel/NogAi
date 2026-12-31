'use strict';
// GitHub, GitLab, Codeberg ve başka Git sunucuları: hesaplar, klasör eşleşmeleri, klasörü depoya gönderme ve depodan indirme.
// Arayüzden bağımsızdır. Hiçbir yolda zorla gönderme (force) yapılmaz; onaydan önce kullanıcının klasörü değişmez.
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { WIN } = require('./python');

const TUR = {
  github: { ad: 'GitHub', adres: 'https://github.com', api: (a) => (a === 'https://github.com' ? 'https://api.github.com' : `${a}/api/v3`), git: 'x-access-token' },
  gitlab: { ad: 'GitLab', adres: 'https://gitlab.com', api: (a) => `${a}/api/v4`, git: 'oauth2' },
  gitea: { ad: 'Codeberg / Gitea', adres: 'https://codeberg.org', api: (a) => `${a}/api/v1` },
  git: { ad: 'Başka Git sunucusu', adres: '' },
};
/** Anahtar oluşturma sayfaları; gereken izinler seçili açılır. */
const ANAHTAR_SAYFASI = {
  github: (a) => `${a}/settings/tokens/new?description=NogAi%20Studio&scopes=repo,workflow`,
  githubDar: (a) => `${a}/settings/personal-access-tokens/new?name=NogAi%20Studio&description=NogAi%20Studio&expires_in=90&contents=write&workflows=write`,
  gitlab: (a) => `${a}/-/user_settings/personal_access_tokens?name=NogAi%20Studio&scopes=api,write_repository`,
  gitea: (a) => `${a}/user/settings/applications`,
};
// Depoya hiç girmemesi gereken dosyalar. Kullanıcı bunlardan birini daha önce depoya eklediyse dokunulmaz.
const YOKSAY = ['node_modules/', '.venv/', 'venv/', '__pycache__/', '.pytest_cache/', '.mypy_cache/', '.ruff_cache/', '.DS_Store', 'Thumbs.db', 'desktop.ini', '~$*', '.env', '.env.*', '!.env.example', '!.env.sample', '!.env.ornek', '*.pem', '*.key', '*.p12', '*.pfx', '*.ppk', 'id_rsa', 'id_ed25519', 'yonetici-parolasi.txt', '.netrc', '.npmrc', '.pypirc'];
const GIZLI = '((^|[^A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|glpat-[A-Za-z0-9_-]{16,}|hf_[A-Za-z0-9]{30,}|AIza[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16}|xox[bpa]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY)';
const EN_BUYUK = 100 * 1024 * 1024;
const UZAK = 'refs/evren/uzak';

const norm = (x) => (WIN ? path.resolve(x).toLowerCase() : path.resolve(x));
const ayni = (a, b) => norm(a) === norm(b);
const adresTemiz = (a) => {
  const u = new URL(String(a).trim());
  if (u.protocol !== 'https:' && !(u.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(u.hostname))) throw new Error('Sunucu adresi https:// ile başlamalı.');
  return (u.origin + u.pathname).replace(/\/+$/, '');
};

/** "sahip/depo", "depo", tam adres veya git@ adresi -> {adres|null, yol, dal}. */
function coz(metin) {
  let s = String(metin || '').trim().replace(/^<|>$/g, ''), adres = null, dal = '';
  const ssh = /^(?:ssh:\/\/)?git@([\w.-]+)[:/](.+)$/.exec(s);
  if (ssh) s = `https://${ssh[1]}/${ssh[2]}`;
  else if (/^(www\.)?(github\.com|gitlab\.com|codeberg\.org|bitbucket\.org)\//i.test(s)) s = 'https://' + s.replace(/^www\./i, '');
  if (/^https?:\/\//i.test(s)) {
    const u = new URL(s), m = /^(.*?)\/(?:-\/)?(?:tree|src\/branch)\/(.+?)\/?$/.exec(u.pathname);
    adres = adresTemiz(u.origin); s = decodeURIComponent(m ? m[1] : u.pathname);
    if (m) dal = decodeURIComponent(m[2]);
    if (/^(github\.com|codeberg\.org)$/i.test(u.hostname)) s = s.split('/').slice(0, 3).join('/');
  }
  s = s.replace(/^\/+|\/+$/g, '').replace(/\.git$/i, '');
  if (!/^[\w.-]+(\/[\w.-]+)*$/.test(s) || s.split('/').some((x) => /^(\.+|-.*)$/.test(x))) throw new Error('Depo adını sahip/depo biçiminde veya tam adresiyle yazın.');
  return { adres, yol: s, dal };
}

class Depolar {
  constructor({ ayarlar, git }) { Object.assign(this, { ayarlar, git }); }

  // ---------------------------------------------------------------- hesaplar
  get v() { return { hesaplar: [], klasorler: [], ...(this.ayarlar.v.depo || {}) }; }
  yaz(y) { this.ayarlar.kaydet({ depo: { ...this.v, ...y } }); }
  async anahtar(id) { return (await this.ayarlar.kasa.get('evren.depo.' + id)) || ''; }
  anahtarlar() { return Promise.all(this.v.hesaplar.map((h) => this.anahtar(h.id))); }

  /** Anahtarı sunucuda dener; çalışırsa kasaya yazar. */
  async hesapEkle({ tur, adres, kullanici, anahtar }) {
    const t = Object.hasOwn(TUR, tur) ? TUR[tur] : null;
    if (!t) throw new Error('Servis seçin.');
    anahtar = String(anahtar || '').trim(); kullanici = String(kullanici || '').trim();
    if (!anahtar || /[\r\n]/.test(anahtar)) throw new Error('Erişim anahtarını yapıştırın.');
    if (!String(adres || t.adres).trim()) throw new Error('Sunucu adresini yazın.');
    adres = adresTemiz(adres || t.adres);
    const h = { tur, adres, kullanici, id: crypto.createHash('sha1').update(`${tur} ${adres} ${kullanici}`).digest('hex').slice(0, 12) };
    if (t.api) {
      const { j, izinler } = await this.api(h, '/user', { anahtar });
      h.kullanici = String(j.login || j.username || ''); h.no = Number(j.id) || 0; h.ad = String(j.name || j.full_name || h.kullanici).slice(0, 80);
      if (!h.kullanici) throw new Error('Sunucu hesap bilgisini göndermedi.');
      if (tur === 'github' && izinler !== null && !/(^|,\s*)repo(,|$)/.test(izinler)) throw new Error('Bu anahtarda "repo" izni yok. "Anahtar al" düğmesiyle izinleri hazır seçilmiş sayfayı açın.');
      h.id = crypto.createHash('sha1').update(`${tur} ${adres} ${h.kullanici}`).digest('hex').slice(0, 12);
    } else if (!kullanici) throw new Error('Kullanıcı adını yazın.');
    await this.ayarlar.kasa.store('evren.depo.' + h.id, anahtar);
    this.yaz({ hesaplar: [...this.v.hesaplar.filter((x) => x.id !== h.id), h] });
    return h;
  }

  async hesapSil(id) {
    await this.ayarlar.kasa.delete('evren.depo.' + id);
    this.yaz({ hesaplar: this.v.hesaplar.filter((h) => h.id !== id) });
  }

  async api(h, yol, { anahtar, govde, serbest, sinyal } = {}) {
    anahtar ??= await this.anahtar(h.id);
    let y;
    try {
      y = await fetch(TUR[h.tur].api(h.adres) + yol, { method: govde ? 'POST' : 'GET', body: govde && JSON.stringify(govde), signal: sinyal ? AbortSignal.any([sinyal, AbortSignal.timeout(30000)]) : AbortSignal.timeout(30000),
        headers: { Accept: 'application/json', 'User-Agent': 'NogAiStudio', ...(govde ? { 'Content-Type': 'application/json' } : {}), ...(anahtar ? (h.tur === 'gitlab' ? { 'PRIVATE-TOKEN': anahtar } : { Authorization: `${h.tur === 'gitea' ? 'token' : 'Bearer'} ${anahtar}` }) : {}) } });
    } catch (e) { if (sinyal?.aborted) throw new Error('Durduruldu.'); throw new Error(`${h.adres} adresine ulaşılamadı: ${e.cause?.code || e.message}`); }
    const j = await y.json().catch(() => null);
    if (!y.ok && !serbest?.includes(y.status)) {
      if (y.status === 401) throw new Error(`${TUR[h.tur].ad} anahtarı geçersiz veya süresi dolmuş. Ayarlar > GitHub ve depolar bölümünden yenileyin.`);
      throw new Error(`${TUR[h.tur].ad} isteği reddetti (${y.status}): ${String(j?.message || j?.error || '').slice(0, 300)}`);
    }
    return { durum: y.status, j: j || {}, izinler: y.headers.get('x-oauth-scopes') };
  }

  // ---------------------------------------------------------------- klasör eşleşmeleri
  esles(kok) { return this.v.klasorler.find((k) => ayni(k.kok, kok)) || null; }
  /** Yalnızca kullanıcı ayarlardan "sormadan gönder" seçebilir; ajan yolu dogrudan değerini değiştiremez. */
  eslesmeYaz({ kok, depo, dal = '', dogrudan }) {
    kok = fs.realpathSync(kok); this.klasorDenetle(kok);
    const h = this.hedef(depo);
    if (dal) this.dalDenetle(dal);
    const eski = this.esles(kok), degisti = !eski || eski.depo !== h.url || (eski.dal || '') !== dal;
    this.yaz({ klasorler: [...this.v.klasorler.filter((k) => !ayni(k.kok, kok)), { kok, depo: h.url, dal, dogrudan: dogrudan ?? (!degisti && !!eski?.dogrudan) }] });
  }
  eslesmeSil(kok) { this.yaz({ klasorler: this.v.klasorler.filter((k) => !ayni(k.kok, kok)) }); }

  klasorDenetle(k) { if ([os.homedir(), path.parse(k).root].some((x) => ayni(x, k))) throw new Error('Ev klasörü veya diskin kökü gönderilemez. Bir proje klasörü seçin.'); }
  dalDenetle(d) { if (!/^[\p{L}\p{N}_][\p{L}\p{N}_./-]*$/u.test(d) || /\.\.|\/\/|\/$|\.$|\.lock(\/|$)/.test(d) || d.length > 200) throw new Error('Dal adı uygun değil.'); }

  /** Depo adını hesap ve adresle eşleştirir. */
  hedef(depo) {
    const c = coz(depo), l = this.v.hesaplar, ayniYer = (h) => c.adres && (h.adres === c.adres || h.adres.startsWith(c.adres + '/'));
    let h = null;
    if (c.adres) { const u = l.filter(ayniYer), sahip = c.yol.split('/')[0].toLowerCase(); h = u.find((x) => x.kullanici.toLowerCase() === sahip) || u[0] || null; } else { const sahip = c.yol.split('/')[0].toLowerCase(); h = (c.yol.includes('/') && l.find((x) => x.kullanici.toLowerCase() === sahip)) || l.find((x) => x.tur === 'github') || l[0] || null; }
    const adres = h ? h.adres : c.adres || TUR.github.adres;
    let yol = c.yol;
    // Sunucu alt yolda duruyorsa (https://ornek.edu/git) yol ondan sonra başlar.
    const alt = new URL(adres).pathname.replace(/^\/|\/$/g, '');
    if (c.adres && alt && yol.startsWith(alt + '/')) yol = yol.slice(alt.length + 1);
    if (!yol.includes('/') && h?.tur !== 'git') {
      if (!h) throw new Error(`"${yol}" deposunun sahibi belli değil. sahip/${yol} biçiminde yazın veya Ayarlar > GitHub ve depolar bölümünden hesabınızı bağlayın.`);
      yol = `${h.kullanici}/${yol}`;
    }
    return { hesap: h, adres, yol, ad: yol.split('/').at(-1), url: `${adres}/${yol}`, dal: c.dal, gorunen: `${new URL(adres).host}/${yol}` };
  }

  async kimlik(h) { return h.hesap ? { adres: h.adres, kullanici: TUR[h.hesap.tur].git || h.hesap.kullanici, anahtar: await this.anahtar(h.hesap.id) } : undefined; }

  /** Deponun varlığı, görünürlüğü ve yazma izni; API'si olmayan sunucuda bilinmez (null). */
  async kunye(h, sinyal) {
    const t = h.hesap?.tur;
    if (!t || !TUR[t].api) return { var: null, acik: null, yazar: null };
    const { durum, j } = await this.api(h.hesap, t === 'gitlab' ? `/projects/${encodeURIComponent(h.yol)}` : `/repos/${h.yol}`, { serbest: [404], sinyal });
    if (durum === 404) return { var: false };
    if (t === 'gitlab') { const s = Math.max(j.permissions?.project_access?.access_level || 0, j.permissions?.group_access?.access_level || 0); return { var: true, acik: j.visibility ? j.visibility === 'public' : null, yazar: j.permissions ? s >= 30 : null, arsiv: !!j.archived }; }
    return { var: true, acik: typeof j.private === 'boolean' ? !j.private : null, yazar: j.permissions ? !!j.permissions.push : null, arsiv: !!j.archived };
  }

  async olustur(h, acik, sinyal) {
    const l = h.yol.split('/'), ad = l.pop(), sahip = l.join('/'), t = h.hesap.tur, benim = sahip.toLowerCase() === h.hesap.kullanici.toLowerCase();
    if (t === 'gitlab') {
      const ek = benim ? {} : { namespace_id: (await this.api(h.hesap, `/namespaces/${encodeURIComponent(sahip)}`, { sinyal })).j.id };
      await this.api(h.hesap, '/projects', { govde: { name: ad, path: ad, visibility: acik ? 'public' : 'private', ...ek }, sinyal });
    } else await this.api(h.hesap, benim ? '/user/repos' : `/orgs/${encodeURIComponent(sahip)}/repos`, { govde: { name: ad, private: !acik }, sinyal });
  }

  async depolarim(ara = '', sinyal) {
    const out = [], q = String(ara).toLocaleLowerCase('tr');
    for (const h of this.v.hesaplar.filter((x) => TUR[x.tur].api)) {
      const { j } = await this.api(h, h.tur === 'gitlab' ? '/projects?membership=true&simple=true&order_by=last_activity_at&per_page=100' : h.tur === 'github' ? '/user/repos?sort=updated&per_page=100' : '/user/repos?limit=50', { sinyal });
      for (const d of Array.isArray(j) ? j : []) out.push({ ad: d.full_name || d.path_with_namespace, url: d.html_url || d.web_url, acik: d.private === undefined ? d.visibility === 'public' : !d.private });
    }
    return out.filter((d) => d.ad && d.ad.toLocaleLowerCase('tr').includes(q));
  }

  // ---------------------------------------------------------------- klasörün durumu
  /** Klasör kendi başına bir depo mu; üst klasördeki deponun parçasıysa ust dolu gelir. */
  yer(kok) {
    if (fs.existsSync(path.join(kok, '.git'))) return { depo: true };
    for (let d = path.dirname(kok); ; d = path.dirname(d)) { if (fs.existsSync(path.join(d, '.git')) && !ayni(d, os.homedir())) return { depo: false, ust: d }; if (d === path.dirname(d)) return { depo: false }; }
  }

  async kaynakAdresi(kok) {
    const r = await this.git.kos(['config', '--get', 'remote.origin.url'], { cwd: kok, serbest: true });
    return r.out.trim();
  }
  /** Git ayarındaki adresi bizim adres biçimine çevirir; içine yazılmış şifre atılır. */
  adresi(url) { try { return this.hedef(url).url; } catch { return ''; } }

  async durum(kok, sinyal) {
    const e = this.esles(kok), y = this.yer(kok), out = { eslesme: e, depo: y.depo, ust: y.ust };
    if (!y.depo || !await this.git.bul()) return out;
    out.kaynak = this.adresi(await this.kaynakAdresi(kok));
    out.dal = (await this.git.kos(['symbolic-ref', '--short', '-q', 'HEAD'], { cwd: kok, serbest: true })).out.trim();
    out.degisen = (await this.git.kos(['status', '--porcelain', '-z'], { cwd: kok, sinyal })).out.split('\0').filter(Boolean).map((x) => x.slice(3));
    return out;
  }

  // ---------------------------------------------------------------- gönderme
  async uzakDallar(h, kimlik, sinyal) {
    const r = await this.git.kos(['ls-remote', '--symref', h.url + '.git', 'HEAD', 'refs/heads/*'], { kimlik, sinyal, sure: 120000 }).catch((e) => { throw this.hata(e, h); });
    return { varsayilan: /^ref: refs\/heads\/(\S+)\tHEAD$/m.exec(r.out)?.[1] || '', dallar: new Set([...r.out.matchAll(/\trefs\/heads\/(\S+)$/gm)].map((m) => m[1])) };
  }

  /** Commit sahibi: önce kullanıcının Git ayarı, yoksa bağlı hesabın gizli e-posta adresi. */
  async yazar(kok, h, dir) {
    const al = async (k) => (await this.git.kos(['config', '--get', k], { cwd: kok, dir, serbest: true })).out.trim();
    const x = h.hesap, ad = (await al('user.name')) || x?.ad || x?.kullanici || 'NogAi Studio';
    const eposta = (await al('user.email')) || (x?.tur === 'github' ? `${x.no}+${x.kullanici}@users.noreply.github.com` : x?.tur === 'gitlab' ? `${x.no}-${x.kullanici}@users.noreply.${new URL(x.adres).hostname}` : `${(x?.kullanici || 'evren').replace(/[^\w.-]/g, '')}@users.noreply.localhost`);
    return { GIT_AUTHOR_NAME: ad, GIT_AUTHOR_EMAIL: eposta, GIT_COMMITTER_NAME: ad, GIT_COMMITTER_EMAIL: eposta };
  }

  /**
   * Gönderilecekleri hesaplar. Klasördeki dosyalar, dal ve Git dizini değişmez; sonuç iptal() veya gonder() ile kapatılmalıdır.
   * @returns {{h, dal, yeniDepo, acik, dosyalar:{d,yol}[], atlanan:string[], gizli:string[], geride:number, commit:number, bos:boolean, dogrudan:boolean}}
   */
  async hazirla({ kok, depo, dal, mesaj, acik = false }, sinyal) {
    kok = fs.realpathSync(kok); this.klasorDenetle(kok);
    const e = this.esles(kok), y = this.yer(kok), G = (a, o) => this.git.kos(a, { cwd: kok, sinyal, ...o });
    if (y.ust) throw new Error(`Bu klasör "${y.ust}" klasöründeki deponun parçası. Bütün depoyu göndermek için o klasörü açın; ayrı depo istiyorsanız klasörü oradan dışarı kopyalayın.`);
    const kaynak = y.depo ? await this.kaynakAdresi(kok) : '';
    if (!depo && !(e?.depo || kaynak)) throw new Error('Bu klasörün deposu belli değil. Kullanıcıya hangi depoya gönderileceğini sor (sahip/depo).');
    const h = this.hedef(depo || e?.depo || kaynak);
    if (!h.hesap) throw new Error(`${new URL(h.adres).host} için bağlı hesap yok. Kullanıcı Ayarlar > GitHub ve depolar bölümünden hesabını bağlamalı.`);
    if (!await this.anahtar(h.hesap.id)) throw new Error('Hesabın anahtarı bu bilgisayarda yok. Ayarlar > GitHub ve depolar bölümünden yeniden bağlayın.');
    const kimlik = await this.kimlik(h), k = await this.kunye(h, sinyal);
    if (k.arsiv) throw new Error(`${h.gorunen} arşivlenmiş, yalnızca okunur.`);
    if (k.var && k.yazar === false) throw new Error(`${h.gorunen} deposuna yazma izniniz yok.`);
    const uzak = k.var === false ? { varsayilan: '', dallar: new Set() } : await this.uzakDallar(h, kimlik, sinyal);

    const gecici = fs.mkdtempSync(path.join(os.tmpdir(), 'evren-depo-')), p = { h, kok, kimlik, gecici, yeniDepo: k.var === false, acik: k.var === false ? !!acik : k.acik, yeniGit: !y.depo };
    p.iptal = () => fs.rmSync(gecici, { recursive: true, force: true });
    try {
      if (p.yeniGit) {
        p.dir = path.join(gecici, 'git');
        await G(['init', '-q', '--bare', p.dir]);
        p.ag = { dir: p.dir, agac: kok };
      } else {
        p.ag = {}; p.dir = (await G(['rev-parse', '--absolute-git-dir'])).out.trim();
        for (const x of ['MERGE_HEAD', 'rebase-merge', 'rebase-apply', 'CHERRY_PICK_HEAD']) if (fs.existsSync(path.join(p.dir, x))) throw new Error('Bu klasörde yarım kalmış bir birleştirme var. Önce o tamamlanmalı.');
      }
      const Y = (a, o) => G(a, { ...p.ag, ...o });
      p.bas = (await Y(['rev-parse', '-q', '--verify', 'HEAD^{commit}'], { serbest: true })).out.trim();
      p.yerelDal = p.yeniGit ? '' : (await Y(['symbolic-ref', '--short', '-q', 'HEAD'], { serbest: true })).out.trim();
      if (p.bas && !p.yerelDal) throw new Error('Bu klasörde bir dal seçili değil (detached HEAD). Önce bir dala geçin.');
      p.dal = dal || h.dal || (e?.depo === h.url && e.dal) || (p.bas ? p.yerelDal : uzak.varsayilan || p.yerelDal || 'main');
      this.dalDenetle(p.dal);
      const uzakta = uzak.dallar.has(p.dal);
      // Yarım geçmişle (depth 1) inmiş klasör başka depoya gidecekse geçmişin tamamı gerekir.
      if (!p.yeniGit && kaynak && this.adresi(kaynak) !== h.url && (await Y(['rev-parse', '--is-shallow-repository'])).out.trim() === 'true') { const o = this.hedef(kaynak); await Y(['fetch', '-q', '--unshallow', '--no-tags', o.url + '.git'], { kimlik: await this.kimlik(o) }).catch((x) => { throw this.hata(x, o); }); }
      if (uzakta) await Y(['fetch', '-q', '--no-tags', '--no-recurse-submodules', h.url + '.git', `+refs/heads/${p.dal}:${UZAK}`], { kimlik }).catch((x) => { throw this.hata(x, h); });
      p.uzak = uzakta ? (await Y(['rev-parse', UZAK])).out.trim() : '';
      if (p.bas && p.uzak && !(await Y(['merge-base', p.bas, p.uzak], { serbest: true })).out.trim()) throw new Error(`${h.gorunen} deposundaki "${p.dal}" dalının geçmişi bu klasörle ilgisiz. Üzerine yazılmadı. Başka bir dal adıyla gönderilebilir (ör. evren).`);

      // Geçici dizinle çalışılır; kullanıcının kendi hazırladığı (stage) seçim onaydan önce değişmez.
      p.index = path.join(gecici, 'index');
      const yoksay = path.join(gecici, 'yoksay'), oz = { index: p.index, ayar: { 'core.excludesFile': yoksay, 'core.safecrlf': 'false', 'advice.addEmbeddedRepo': 'false' } };
      fs.writeFileSync(yoksay, `${YOKSAY.join('\n')}\n${await this.git.genelYoksay()}`);
      p.kaplama = !p.bas && !!p.uzak;        // ilk gönderim ama depoda dosya var: depodakiler silinmez, klasördekiler üzerine gelir
      if (p.kaplama) await Y(['read-tree', p.uzak], oz);
      else if (fs.existsSync(path.join(p.dir, 'index'))) fs.copyFileSync(path.join(p.dir, 'index'), p.index);
      await Y(p.kaplama ? ['add', '--ignore-removal', '--', '.'] : ['add', '-A', '--', '.'], oz).catch((x) => { throw new Error(/does not have a commit checked out/.test(x.message) ? `Klasörün içinde boş bir Git deposu var: ${/'([^']+)'/.exec(x.message)?.[1] || ''}. İçindeki .git klasörü silinmeli veya klasör dışarı taşınmalı.` : x.message); });
      // İçteki ayrı depolar dosya olarak gitmez; yarım bağlantı bırakmamak için çıkarılır.
      const eskiAlt = new Set(p.bas ? (await Y(['ls-tree', '-r', '-z', p.bas])).out.split('\0').filter((x) => x.startsWith('160000')).map((x) => x.split('\t')[1]) : []);
      const alt = (await Y(['ls-files', '-s', '-z'], oz)).out.split('\0').filter((x) => x.startsWith('160000')).map((x) => x.split('\t')[1]).filter((x) => !eskiAlt.has(x));
      if (alt.length) await Y(['rm', '-q', '-f', '--cached', '--', ...alt], oz);
      p.atlanan = [...alt.map((x) => `${x}/ (ayrı depo)`), ...(await Y(['ls-files', '-o', '-i', '-z', '--directory', `--exclude-from=${yoksay}`], oz)).out.split('\0').filter(Boolean)];

      const agac = (await Y(['write-tree'], oz)).out.trim(), ust = p.bas || p.uzak, bosAgac = (await Y(['hash-object', '-t', 'tree', '--stdin'], { girdi: '' })).out.trim();
      p.env = await this.yazar(kok, h, p.yeniGit ? p.dir : undefined);
      if (!ust && agac === bosAgac) throw new Error('Klasörde gönderilecek dosya yok.');
      p.mesaj = String(mesaj || '').trim().slice(0, 2000) || 'NogAi Studio ile güncellendi';
      p.yeniCommit = !(ust && (await Y(['rev-parse', `${ust}^{tree}`])).out.trim() === agac);
      p.c = p.yeniCommit ? (await Y(['commit-tree', agac, ...(ust ? ['-p', ust] : []), '-F', '-'], { girdi: p.mesaj, env: p.env })).out.trim() : ust;

      const aralik = p.uzak ? [p.c, '^' + p.uzak] : [p.c], sayi = async (a) => Number((await Y(['rev-list', '--count', ...a])).out.trim());
      p.commit = await sayi(aralik); p.geride = p.uzak ? await sayi([p.uzak, '^' + p.c]) : 0;
      p.bos = !p.commit && !!p.uzak;
      const ortak = p.uzak ? (await Y(['merge-base', p.c, p.uzak])).out.trim() : bosAgac;
      const f = (await Y(['diff-tree', '-r', '-z', '--no-renames', '--name-status', ortak, p.c])).out.split('\0'); p.dosyalar = [];
      for (let i = 0; i + 1 < f.length; i += 2) p.dosyalar.push({ d: f[i], yol: f[i + 1] });
      const nesne = (await Y(['rev-list', '--objects', ...aralik])).out, buyuk = p.commit ? (await Y(['cat-file', '--batch-check=%(objecttype) %(objectsize) %(rest)'], { girdi: nesne })).out.split('\n').map((x) => /^blob (\d+) (.*)$/.exec(x)).filter((m) => m && +m[1] > EN_BUYUK) : [];
      if (buyuk.length) throw new Error(`100 MB'tan büyük dosya gönderilemez: ${buyuk.slice(0, 10).map((m) => `${m[2]} (${Math.round(m[1] / 1048576)} MB)`).join(', ')}. Dosyayı klasörden taşıyın veya .gitignore dosyasına ekleyin.`);
      // Yalnız son hâl değil, ilk kez gidecek bütün commit'ler taranır.
      p.gizli = p.commit ? [...new Set((await Y(['log', '--format=', '--name-only', '-z', '--no-textconv', '--no-ext-diff', '--no-renames', '-G' + GIZLI, ...aralik])).out.split(/[\0\n]/).filter(Boolean))] : [];
      // Doğrudan gönderim: kullanıcı bu klasör ve depoyu ayarlardan seçmişse, şüpheli bir şey yoksa.
      p.dogrudan = !!(e?.dogrudan && e.depo === h.url && !p.yeniDepo && !p.gizli.length && (e.dal ? p.dal === e.dal : !dal && !h.dal));
      return p;
    } catch (x) { p.iptal(); throw x; }
  }

  /** hazirla() sonucunu uygular. Gönderilen commit, kullanıcının gördüğü commit'tir. */
  async gonder(p, { cakisma } = {}, sinyal) {
    const G = (a, o) => this.git.kos(a, { cwd: p.kok, sinyal, ...p.ag, ...o });
    let kaydedildi = false, son = p.c;
    try {
      if (p.yeniDepo) await this.olustur(p.h, p.acik, sinyal);
      if (!p.yeniGit) {
        const simdi = (await G(['rev-parse', '-q', '--verify', 'HEAD^{commit}'], { serbest: true })).out.trim();
        if (simdi !== p.bas) throw new Error('Klasördeki depo bu sırada değişti. Yeniden deneyin.');
        if (p.yeniCommit || !p.bas) {
          const kilit = path.join(p.dir, 'index.lock');
          try { fs.copyFileSync(p.index, kilit, fs.constants.COPYFILE_EXCL); } catch { throw new Error('Başka bir Git programı bu klasörde çalışıyor. O bitince yeniden deneyin.'); }
          try { await G(['update-ref', '-m', 'evren: gönderim', 'HEAD', p.c, p.bas || '0'.repeat(p.c.length)]); fs.renameSync(kilit, path.join(p.dir, 'index')); } catch (e) { fs.rmSync(kilit, { force: true }); throw e; }
          kaydedildi = true;
        }
        if (p.geride) {
          const r = await G(['merge', '--no-edit', '-m', `${p.h.gorunen} ile birleştirildi`, ...(cakisma ? ['-X', cakisma === 'depodaki' ? 'theirs' : 'ours'] : []), UZAK], { env: p.env, serbest: true });
          if (r.kod !== 0) {
            const l = (await G(['diff', '--name-only', '-z', '--diff-filter=U'], { serbest: true })).out.split('\0').filter(Boolean);
            await G(['merge', '--abort'], { serbest: true });
            throw new Error(l.length ? `Depoda aynı yerler başkası tarafından da değiştirilmiş: ${l.slice(0, 20).join(', ')}. Hiçbir şey gönderilmedi, klasördeki dosyalar olduğu gibi duruyor. Kullanıcıya hangisinin kalacağını sor; sonra cakisma alanına "benimki" veya "depodaki" yaz.` : `Depodaki yeni değişiklikler alınamadı: ${(r.err || r.out).trim().slice(-400)}`);
          }
          son = (await G(['rev-parse', 'HEAD'])).out.trim();
        }
      }
      await G(['push', '--porcelain', p.h.url + '.git', `${son}:refs/heads/${p.dal}`], { kimlik: p.kimlik }).catch((e) => { throw this.hata(e, p.h); });
      const inen = await this.yerlestir(p, son, G);
      return { inen, son, adres: p.h.url, birlesen: p.geride };
    } catch (e) {
      if (kaydedildi && !/Hiçbir şey gönderilmedi/.test(e.message)) e.message += ' Değişiklikler bu bilgisayardaki depoya kaydedildi; sorun giderilince yeniden gönderilebilir.';
      throw e;
    } finally {
      if (!p.yeniGit) await this.git.kos(['update-ref', '-d', UZAK], { cwd: p.kok, serbest: true }).catch(() => {});
      p.iptal();
    }
  }

  /** Gönderim başarılı olunca klasörü o depoya bağlar; depoda olup klasörde olmayan dosyaları klasöre yazar. */
  async yerlestir(p, son, G) {
    const url = p.h.url + '.git';
    if (p.yeniGit) {
      await G(['update-ref', `refs/heads/${p.dal}`, son]); await G(['symbolic-ref', 'HEAD', `refs/heads/${p.dal}`]);
      await G(['update-ref', '-d', UZAK], { serbest: true });
      await G(['config', 'core.bare', 'false']);
      fs.copyFileSync(p.index, path.join(p.dir, 'index'));
    }
    const kaynak = (await G(['config', '--get', 'remote.origin.url'], { serbest: true })).out.trim(), yerel = p.yeniGit ? p.dal : p.yerelDal;
    if (!kaynak) { await G(['config', 'remote.origin.url', url]); await G(['config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*']); }
    if (!kaynak || this.adresi(kaynak) === p.h.url) {
      await G(['update-ref', `refs/remotes/origin/${p.dal}`, son]);
      if (yerel && !(await G(['config', '--get', `branch.${yerel}.remote`], { serbest: true })).out.trim()) { await G(['config', `branch.${yerel}.remote`, 'origin']); await G(['config', `branch.${yerel}.merge`, `refs/heads/${p.dal}`]); }
    }
    if (p.yeniGit) {
      const hedef = path.join(p.kok, '.git');
      if (fs.existsSync(hedef)) throw new Error('Gönderildi, ama bu sırada klasörde başka bir Git deposu oluştu; klasör bağlanmadı.');
      fs.cpSync(p.dir, hedef, { recursive: true });
    }
    if (!p.kaplama) return [];
    const o = { cwd: p.kok }, eksik = (await this.git.kos(['ls-files', '-d', '-z'], o)).out.split('\0').filter(Boolean);
    // Kullanıcının ayrı depo olarak tuttuğu veya aynı adla klasör bulunan yerlere yazılmaz.
    if (eksik.length) await this.git.kos(['checkout-index', '-q', '-z', '--stdin'], { ...o, girdi: eksik.join('\0') + '\0', serbest: true });
    return eksik;
  }

  // ---------------------------------------------------------------- indirme
  /** Depoyu hedef klasöre indirir; hedef o deponun eski kopyasıysa günceller. */
  async indir({ depo, hedef, dal, gecmis = false }, sinyal, cikti) {
    const h = this.hedef(depo), kimlik = await this.kimlik(h);
    dal = dal || h.dal; if (dal) this.dalDenetle(dal);
    const doluMu = fs.existsSync(hedef) && fs.readdirSync(hedef).length > 0;
    if (doluMu && fs.existsSync(path.join(hedef, '.git'))) return this.guncelle(h, kimlik, hedef, dal, sinyal);
    if (doluMu) throw new Error('Hedef klasör boş değil. Başka bir klasör adı ver.');
    const vardi = fs.existsSync(hedef);
    fs.mkdirSync(path.dirname(hedef), { recursive: true });
    try {
      await this.git.kos(['clone', '--progress', '--no-recurse-submodules', ...(gecmis ? [] : ['--depth', '1']), ...(dal ? ['--branch', dal] : []), '--', h.url + '.git', hedef], { kimlik, sinyal, cikti: cikti && ((d, t) => t === 'err' && cikti(d)) });
    } catch (e) {
      if (vardi) for (const x of fs.readdirSync(hedef)) fs.rmSync(path.join(hedef, x), { recursive: true, force: true }); else fs.rmSync(hedef, { recursive: true, force: true });
      throw this.hata(e, h);
    }
    const l = (await this.git.kos(['ls-files', '-z'], { cwd: hedef })).out.split('\0').filter(Boolean);
    return { h, yeni: true, dosya: l.length, dal: (await this.git.kos(['symbolic-ref', '--short', '-q', 'HEAD'], { cwd: hedef, serbest: true })).out.trim(), lfs: /filter=lfs/.test(oku(path.join(hedef, '.gitattributes'))), altDepo: fs.existsSync(path.join(hedef, '.gitmodules')) };
  }

  async guncelle(h, kimlik, kok, dal, sinyal) {
    const G = (a, o) => this.git.kos(a, { cwd: kok, sinyal, ...o }), kaynak = this.adresi(await this.kaynakAdresi(kok));
    if (kaynak !== h.url) throw new Error(`Bu klasör başka bir deponun kopyası (${kaynak || 'adresi yok'}). Başka bir klasör adı ver.`);
    const yerel = (await G(['symbolic-ref', '--short', '-q', 'HEAD'], { serbest: true })).out.trim();
    if (!yerel) throw new Error('Bu klasörde bir dal seçili değil (detached HEAD).');
    if (dal && dal !== yerel) throw new Error(`Klasörde "${yerel}" dalı açık. "${dal}" dalını ayrı bir klasöre indir.`);
    await G(['fetch', '-q', '--no-tags', '--no-recurse-submodules', h.url + '.git', `+refs/heads/${yerel}:${UZAK}`], { kimlik }).catch((e) => { throw this.hata(e, h); });
    try {
      const once = (await G(['rev-parse', 'HEAD'])).out.trim(), r = await G(['merge', '--no-edit', UZAK], { env: await this.yazar(kok, h), serbest: true });
      if (r.kod !== 0) {
        const l = (await G(['diff', '--name-only', '-z', '--diff-filter=U'], { serbest: true })).out.split('\0').filter(Boolean);
        await G(['merge', '--abort'], { serbest: true });
        const y = [...(r.err + r.out).matchAll(/^\t(.+)$/gm)].map((m) => m[1]);
        throw new Error(l.length || y.length ? `Bu dosyalar hem burada hem depoda değişmiş, güncellenmedi: ${(l.length ? l : y).slice(0, 20).join(', ')}. Klasördeki dosyalar olduğu gibi duruyor.` : `Güncellenemedi: ${(r.err || r.out).trim().slice(-400)}`);
      }
      const son = (await G(['rev-parse', 'HEAD'])).out.trim();
      await G(['update-ref', `refs/remotes/origin/${yerel}`, UZAK]);
      return { h, yeni: false, dal: yerel, degisen: once === son ? [] : (await G(['diff', '--name-only', '-z', once, son])).out.split('\0').filter(Boolean) };
    } finally { await this.git.kos(['update-ref', '-d', UZAK], { cwd: kok, serbest: true }).catch(() => {}); }
  }

  /** Git'in İngilizce hatasını kullanıcının anlayacağı nedene çevirir. */
  hata(e, h) {
    if (!e.git) return e;
    const m = e.message, d = h.gorunen, host = new URL(h.adres).host;
    const n = [
      [/non-fast-forward|fetch first|cannot lock ref/i, 'Depo bu sırada değişti. Yeniden deneyin.'],
      [/without `?workflow`? scope|workflows? permission/i, 'Anahtarın .github/workflows dosyalarını değiştirme izni yok. "Anahtar al" düğmesiyle yeni anahtar oluşturun.'],
      [/GH013|GH009|push protection|secret/i, `${host} dosyalarda gizli anahtar bulup gönderimi reddetti.`],
      [/protected branch|GH006/i, 'Bu dal korumalı. Başka bir dal adıyla gönderin.'],
      [/GH001|exceeds .*file size|larger than/i, `${host} çok büyük bir dosya yüzünden gönderimi reddetti.`],
      [/GH008|LFS object/i, 'Depo Git LFS kullanıyor ve büyük dosyaların kendisi henüz yüklenmemiş. Terminalde "git lfs push origin --all" çalıştırıp yeniden deneyin.'],
      [/GH007/i, 'GitHub e-posta gizliliği ayarı gönderimi engelledi. Git ayarındaki e-posta yerine GitHub noreply adresinizi kullanın.'],
      [/Remote branch .* not found|couldn't find remote ref/i, 'Bu dal depoda yok.'],
      [/repository .*not found|returned error: 404|not found/i, `${d} bulunamadı. Adı yanlış olabilir${h.hesap ? ' veya bağlı hesabın izni yoktur' : '; özel bir depoysa önce Ayarlar > GitHub ve depolar bölümünden hesabınızı bağlayın'}.`],
      [/Authentication failed|could not read Username|terminal prompts disabled|returned error: 40[13]|Permission to .* denied/i, h.hesap ? `${host} erişime izin vermedi. Anahtarın süresi dolmuş veya bu depoya izni olmayabilir.` : `${d} açılamadı: depo yok ya da özel. Özel depo için Ayarlar > GitHub ve depolar bölümünden hesabınızı bağlayın.`],
      [/Could not resolve host|Failed to connect|timed out|Connection (reset|refused)/i, `${host} adresine ulaşılamadı. İnternet bağlantınızı denetleyin.`],
    ].find(([re]) => re.test(m));
    return new Error(n ? `${n[1]}\n(${m.split('\n').filter((x) => /fatal|error|remote:|rejected/i.test(x)).slice(0, 4).join(' ').slice(0, 400)})` : `Git hatası: ${m.slice(-600)}`);
  }
}
const oku = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch { return ''; } };

module.exports = { Depolar, coz, TUR, ANAHTAR_SAYFASI, YOKSAY };
