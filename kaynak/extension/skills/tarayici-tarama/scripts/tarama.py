"""Kullanıcının kendi bilgisayarında ve ağında, izin verdiği sitelerde akademik arama.

Kurallar:
- Her site için izni kullanıcı, açılan tarayıcı penceresindeki düğmeyle verir. Ajan izin veremez.
- Sitenin robots.txt dosyası otomatik okumaya izin vermiyorsa sayfa yalnızca kullanıcı düğmeye basınca okunur.
- Robot denetimi, giriş ve koşul ekranlarına dokunulmaz; kullanıcı kendisi geçer.
- Çağrı başına site başına tek sayfa. Dosya yalnızca kullanıcı tıklarsa iner.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import secrets
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import evren_yerel as yerel
from evren_sdk import ayar, cikti_klasoru, yz_reddet

GUNLUK = 40                 # site başına günde açılacak en çok sayfa
ARA = 5                     # aynı siteye iki istek arası en az saniye
BEKLE = 240                 # kullanıcının düğmeye basması için saniye
OKUNAN = 30_000

# {sorgu} yerine arama sözcükleri gelir. {sorgu} yoksa sayfa açılır, aramayı kullanıcı yapar.
SITELER = {
    "dergipark": ("DergiPark", "https://dergipark.org.tr/tr/search?q={sorgu}&section=articles"),
    "yoktez": ("YÖK Ulusal Tez Merkezi", "https://tez.yok.gov.tr/UlusalTezMerkezi/"),
    "trdizin": ("TR Dizin", "https://search.trdizin.gov.tr/tr/yayin/ara?q={sorgu}"),
    "scholar": ("Google Akademik", "https://scholar.google.com/"),      # sonuç sayfası otomatik açılmaz: aramayı kullanıcı yapar
    "sciencedirect": ("ScienceDirect", "https://www.sciencedirect.com/search?qs={sorgu}"),
    "scopus": ("Scopus", "https://www.scopus.com/"),
    "wos": ("Web of Science", "https://www.webofscience.com/"),
    "ieee": ("IEEE Xplore", "https://ieeexplore.ieee.org/search/searchresult.jsp?queryText={sorgu}"),
    "springer": ("SpringerLink", "https://link.springer.com/search?query={sorgu}"),
    "wiley": ("Wiley Online Library", "https://onlinelibrary.wiley.com/action/doSearch?AllField={sorgu}"),
    "tandf": ("Taylor & Francis Online", "https://www.tandfonline.com/action/doSearch?AllField={sorgu}"),
    "sage": ("Sage Journals", "https://journals.sagepub.com/action/doSearch?AllField={sorgu}"),
    "jstor": ("JSTOR", "https://www.jstor.org/action/doBasicSearch?Query={sorgu}"),
}


# ---------------------------------------------------------------- izin kaydı
def _kok() -> Path:
    t = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    p = Path(t) / "EvrenStudio" / "tarayici-tarama"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _oku() -> dict:
    try:
        d = json.loads((_kok() / "izinler.json").read_text(encoding="utf-8"))
        return {"siteler": dict(d.get("siteler") or {}), "sayac": dict(d.get("sayac") or {})}
    except (OSError, ValueError, AttributeError):
        return {"siteler": {}, "sayac": {}}


def _yaz(d: dict) -> None:
    g = _kok() / "izinler.tmp"
    g.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    g.replace(_kok() / "izinler.json")


def site_adi(adres: str) -> str:
    h = (urllib.parse.urlsplit(adres).hostname or "").lower().rstrip(".")
    return h[4:] if h.startswith("www.") else h


def _sayfa_hakki(site: str) -> None:
    d, gun = _oku(), dt.date.today().isoformat()
    s = d["sayac"].get(site) or {}
    n, son = (s.get("n", 0) if s.get("gun") == gun else 0), s.get("son", 0)
    if n >= GUNLUK:
        raise RuntimeError(f"{site} için bugünkü {GUNLUK} sayfa sınırı doldu. Sınır, kurum erişiminizin kesilmemesi içindir.")
    kalan = ARA - (time.time() - son)
    if 0 < kalan <= ARA:
        time.sleep(kalan)
    d["sayac"][site] = {"gun": gun, "n": n + 1, "son": time.time()}
    _yaz(d)


# ---------------------------------------------------------------- robots.txt
def robots_izni(metin: str, yol: str) -> bool:
    """RFC 9309: '*' grubunda en uzun eşleşen kural geçerlidir, eşitlikte izin kazanır."""
    grup, kural, etkin, ajan_satiri = [], [], False, False
    for s in metin.splitlines():
        s = s.split("#", 1)[0].strip()
        if ":" not in s:
            continue
        a, d = (x.strip() for x in s.split(":", 1))
        a = a.lower()
        if a == "user-agent":
            etkin = (etkin if ajan_satiri else False) or d == "*"
            ajan_satiri = True
        elif a in ("allow", "disallow"):
            ajan_satiri = False
            if etkin and d:
                kural.append((d, a == "allow"))
        else:
            continue
    for d, izin in kural:
        kalip = "".join(".*" if c == "*" else re.escape(c) for c in d.rstrip("$")) + ("$" if d.endswith("$") else "")
        if re.match(kalip, yol):
            grup.append((len(d), izin))
    return max(grup)[1] if grup else True


class _Yonlendirme(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


def _getir(adres: str, yonlen: bool = True) -> tuple[int, str, str]:
    """(durum, metin, yönlendirme adresi). Sistemin vekil sunucu ayarına uyar."""
    ac = urllib.request.build_opener(*([] if yonlen else [_Yonlendirme]))
    try:
        with ac.open(urllib.request.Request(adres, headers={"User-Agent": "NogAiStudio/1.1"}), timeout=15) as r:
            return r.status, r.read(500_000).decode("utf-8", "replace"), ""
    except urllib.error.HTTPError as e:
        return e.code, "", e.headers.get("Location") or ""


def _otomatik_okunur(adres: str) -> bool:
    u = urllib.parse.urlsplit(adres)
    try:
        durum, metin, _ = _getir(f"{u.scheme}://{u.netloc}/robots.txt")
    except (OSError, ValueError):               # okunamıyorsa izin yok sayılır
        return False
    return durum in (404, 410) or durum == 200 and robots_izni(metin, (u.path or "/") + (f"?{u.query}" if u.query else ""))


# ---------------------------------------------------------------- tarayıcı
IZIN_SAYFASI = """<!doctype html><html lang="tr"><meta charset="utf-8"><title>NogAi Studio izin istiyor</title>
<style>:root{color-scheme:light dark}body{font:17px/1.55 "Segoe UI",system-ui,sans-serif;max-width:620px;margin:12vh auto;padding:0 24px}h1{font-size:24px;line-height:1.3}
ul{padding-left:20px}button{font:inherit;padding:10px 18px;margin:8px 8px 0 0;border:1px solid #888;border-radius:6px;background:transparent;color:inherit;cursor:pointer}
button.ana{background:#1f5fbf;border-color:#1f5fbf;color:#fff}button:focus-visible{outline:3px solid #7fb0ff;outline-offset:2px}small{opacity:.75}</style>
<h1>NogAi Studio <b>%SITE%</b> sitesinde arama yapmak istiyor</h1>
<p>%NEDEN%</p>
<ul><li>Site bu pencerede, sizin bilgisayarınızdan ve ağınızdan açılır.</li><li>Yalnızca açılan sayfanın yazısı okunur ve seçtiğiniz yapay zekâ modeline gönderilir.</li><li>Şifre girilmez, robot denetimi geçilmez, dosya kendiliğinden indirilmez.</li></ul>
<button class="ana" id="bir">Yalnızca bu sefer</button><button id="hep">Bu site için hep izin ver</button><button id="red">İzin verme</button>
<p><small>Verdiğiniz izni sohbette “tarayıcı izinlerini kaldır” diyerek geri alabilirsiniz.</small></p>
<script>for(const b of document.querySelectorAll('button'))b.addEventListener('click',e=>{if(e.isTrusted)window.evrenIzin(b.id,'%NO%')})</script></html>"""

DUGME = """() => { if (document.getElementById('evren-dugme')) return;
 const k=document.createElement('div');k.id='evren-dugme';k.style.cssText='position:fixed;right:20px;bottom:20px;z-index:2147483647';
 const g=k.attachShadow({mode:'closed'});const b=document.createElement('button');b.textContent="Bu sayfayı NogAi'ye aktar";
 b.style.cssText='font:600 16px Segoe UI,system-ui,sans-serif;padding:14px 20px;border:2px solid #fff;border-radius:8px;background:#1f5fbf;color:#fff;cursor:pointer;box-shadow:0 2px 12px rgba(0,0,0,.35)';
 b.addEventListener('click',e=>{if(e.isTrusted){b.textContent='Aktarılıyor';window.evrenAktar()}});g.append(b);document.documentElement.append(k);}"""

ADAYLAR = """() => { const out=[],gor=new Set();
 for(const a of document.querySelectorAll('a[href]')){ const t=(a.innerText||'').trim().replace(/\\s+/g,' ');
  if(t.length<25||t.length>350||t.split(' ').length<4||a.closest('nav,header,footer'))continue;
  const u=a.href; if(/\\/(dergi|yazar|kurum|authors?|profile|user|citations)[\\/?]/i.test(new URL(u,location.href).pathname+'/')||!/^https?:/.test(u)||gor.has(u)||gor.has(t))continue; gor.add(u);gor.add(t);
  let k=a; for(let i=0;i<9&&k.parentElement;i++){ const p=k.parentElement; const n=(k.innerText||'').length; if((p.innerText||'').length>2500||(n>t.length+40&&[...p.children].filter(x=>x.tagName===k.tagName&&x.className===k.className).length>2))break; k=p; }
  const m=(k.innerText||'').trim().replace(/\\s+/g,' ').slice(0,700);
  const d=((k.innerHTML+' '+u).match(/10\\.\\d{4,9}\\/[^\\s"'<>&?#]+/)||[''])[0];
  if(m.length>t.length+40){ if(gor.has(m))continue; gor.add(m); }      // aynı sonucun dergi veya yazar bağlantısı
  out.push({baslik:t,adres:u,cevre:m,doi:d}); if(out.length>=40)break; }
 return out; }"""

ENGEL = re.compile(r"captcha|robot olmad|are you a robot|unusual traffic|olağan dışı trafik|verify you are human|insan olduğunuzu|just a moment|checking your browser|access denied|erişim engellendi", re.I)


class Reddedildi(RuntimeError):
    pass


class Pencere:
    """Kullanıcının kurulu Edge veya Chrome'u, NogAi'ye ait ayrı bir profille, görünür pencerede."""

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        sec = {"edge": "msedge", "chrome": "chrome"}.get(str(ayar("TARAYICI", "edge")).strip().lower(), "msedge")
        hata = None
        self.b = None
        kanallar = [{"channel": k} for k in dict.fromkeys([sec, "msedge", "chrome"])]
        if os.name != "nt" and (y := yerel.tarayici()):      # Linux ve Mac: Chromium ve Brave de olur
            kanallar.append({"executable_path": y})
        profil = Path.home() / "snap/chromium/common/evren-studio/tarama" if os.name != "nt" and len(kanallar) > 2 and yerel.snap_mi(kanallar[-1].get("executable_path", "")) else _kok() / "profil"
        for kanal in kanallar:
            try:
                self.b = self.pw.chromium.launch_persistent_context(str(profil), **kanal, headless=False, no_viewport=True, accept_downloads=True, args=["--start-maximized"])
                break
            except Exception as e:  # noqa: BLE001
                hata = e
        if self.b is None:
            self.pw.stop()
            raise RuntimeError(f"Edge veya Chrome açılamadı. NogAi'nin açtığı eski bir pencere varsa kapatın. ({str(hata).splitlines()[0][:200]})")
        self.izinler, self.tek, self.olay, self.inen, self.no = _oku()["siteler"], set(), "", [], ""
        self.s = self.b.pages[0] if self.b.pages else self.b.new_page()
        self.b.expose_binding("evrenIzin", self._izin)
        self.b.expose_binding("evrenAktar", self._aktar)
        self.b.on("page", lambda s: s.on("download", self._indi))
        self.s.on("download", self._indi)
        return self

    def __exit__(self, *_):
        try:
            self.b.close()
        finally:
            self.pw.stop()

    def _izin(self, kaynak, deger, no=""):
        if self.no and no == self.no:                   # numarayı yalnızca kendi izin sayfamız bilir; site izin veremez
            self.olay = "izin:" + str(deger)

    def _aktar(self, kaynak):
        self.olay, self.s = "aktar", kaynak["page"]

    def _indi(self, d):
        """Kullanıcının tıklayarak indirdiği dosyayı proje klasörüne koyar."""
        k = cikti_klasoru() / "makaleler"
        k.mkdir(exist_ok=True)
        ad = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", d.suggested_filename).strip(" .") or "dosya"
        f, n = k / ad, 2
        while f.exists():
            f, n = k / f"{Path(ad).stem}-{n}{Path(ad).suffix}", n + 1
        d.save_as(f)
        self.inen.append(str(f))

    def _bekle(self, on_ek: str, sure: float) -> str:
        son = time.time() + sure
        while time.time() < son:
            if self.olay.startswith(on_ek):
                return self.olay
            if not self.b.pages:
                raise Reddedildi("Pencere kapatıldı.")
            (self.s if not self.s.is_closed() else self.b.pages[-1]).wait_for_timeout(250)
        return ""

    def izin_iste(self, site: str, neden: str) -> None:
        if site in self.izinler or site in self.tek:
            return
        if self.s.is_closed():
            self.s = self.b.new_page()
        self.no, self.olay = secrets.token_hex(16), ""
        self.s.goto("about:blank")
        self.s.set_content(IZIN_SAYFASI.replace("%NO%", self.no).replace("%SITE%", html.escape(site)).replace("%NEDEN%", html.escape(neden)))
        self.s.bring_to_front()
        print(f"{site} için tarayıcı penceresinde izin bekleniyor.")
        y = self._bekle("izin:", 180)
        self.no = ""
        if y == "izin:hep":
            d = _oku()
            d["siteler"][site] = dt.date.today().isoformat()
            _yaz(d)
            self.izinler = d["siteler"]
        elif y == "izin:bir":
            self.tek.add(site)
        else:
            raise Reddedildi(f"Kullanıcı {site} için izin vermedi." if y else f"{site} için izin yanıtı gelmedi.")

    def _doi_hedefi(self, adres: str) -> str:
        """doi.org yalnızca yönlendirir; izni gidilecek yayıncı sitesi için istemek üzere hedefi önceden öğrenir."""
        if site_adi(adres) != "doi.org":
            return adres
        try:
            durum, _, h = _getir(adres, yonlen=False)
        except (OSError, ValueError):
            return adres
        if durum == 404:
            raise RuntimeError("Bu DOI kayıtlı değil.")
        return h if h.startswith("https://") else "https://" + h[7:] if h.startswith("http://") else adres

    def ac(self, adres: str, neden: str, elle: bool = False) -> dict:
        """Sayfayı açar; okunmasına izin varsa okur, yoksa kullanıcının düğmesini bekler."""
        adres = self._doi_hedefi(adres)
        ilk = site_adi(adres)
        yz_reddet(adres)
        self.izin_iste(ilk, neden)
        _sayfa_hakki(ilk)
        otomatik = not elle and _otomatik_okunur(adres)
        try:
            self.s.goto(adres, wait_until="domcontentloaded", timeout=45_000)
        except Exception as e:  # noqa: BLE001 - zaman aşımında bile sayfa çoğu kez açılmıştır
            if self.s.url in ("about:blank", "") or self.s.url.startswith("chrome-error:"):
                raise RuntimeError(f"{ilk} açılamadı: {str(e).splitlines()[0][:150]}") from None
        try:
            self.s.wait_for_load_state("networkidle", timeout=8_000)
        except Exception:  # noqa: BLE001
            pass
        son = site_adi(self.s.url)
        yz_reddet(self.s.url)
        if son != ilk:                                  # doi.org -> yayıncı gibi yönlendirmeler
            hedef = self.s.url
            self.izin_iste(son, f"{ilk} sizi bu siteye yönlendirdi. {neden}")
            if self.s.url != hedef:
                _sayfa_hakki(son)
                self.s.goto(hedef, wait_until="domcontentloaded", timeout=45_000)
            otomatik = not elle and _otomatik_okunur(hedef)
        baslik, govde = self.s.title(), self.s.inner_text("body")
        engel = bool(ENGEL.search(baslik + " " + govde[:1500])) or self.s.locator("input[type=password]:visible").count() > 0
        if not otomatik or engel or len(govde.strip()) < 200:
            print(f"{son}: sayfa hazır olunca penceredeki “Bu sayfayı NogAi'ye aktar” düğmesine basın.")
            self._dugme_bekle()
            yz_reddet(self.s.url)
            son, baslik, govde = site_adi(self.s.url), self.s.title(), self.s.inner_text("body")
        r = {"site": son, "adres": self.s.url, "baslik": baslik, "metin": govde, "adaylar": self.s.evaluate(ADAYLAR), "elle": not otomatik or engel}
        self.izin_iste(son, "Aktarmak istediğiniz sayfa bu sitede.")       # kullanıcı başka siteye geçtiyse; reddederse r verilmez
        return r

    def _dugme_bekle(self):
        son = time.time() + BEKLE
        self.olay = ""
        while time.time() < son:
            for s in self.b.pages:                      # kullanıcı başka sayfaya geçerse düğme yeniden konur
                try:
                    s.evaluate(DUGME)
                except Exception:  # noqa: BLE001 - sayfa o sırada yükleniyor
                    pass
            if not self.b.pages:
                raise Reddedildi("Pencere kapatıldı.")
            self.b.pages[-1].wait_for_timeout(500)
            if self.olay == "aktar":
                self.s.wait_for_timeout(200)
                return
        raise Reddedildi("Beklenen sürede sayfa aktarılmadı.")


# ---------------------------------------------------------------- araçlar
def _hedef(x: str, sorgu: str) -> tuple[str, str, bool]:
    """(ad, adres, kullanıcı mı arayacak)"""
    x = str(x).strip()
    q = urllib.parse.quote_plus(sorgu)
    a = x.lower().replace(" ", "")
    if a in SITELER:
        return SITELER[a][0], SITELER[a][1].replace("{sorgu}", q), "{sorgu}" not in SITELER[a][1]
    if not re.match(r"https://", x):
        raise ValueError(f"'{x}' tanınmıyor. Seçenekler: {', '.join(SITELER)} ya da https:// ile başlayan arama adresi ({{sorgu}} yer tutucusuyla).")
    return site_adi(x), x.replace("{sorgu}", q), "{sorgu}" not in x


def _indirilen(p) -> str:
    return "\nKullanıcının indirdiği dosyalar: " + ", ".join(p.inen) if p.inen else ""


def tarayicida_ara(sorgu: str, siteler: list[str]) -> str:
    """Kullanıcının izniyle, onun tarayıcısında ve ağında arama yapar."""
    l = [siteler] if isinstance(siteler, str) else list(siteler or [])
    if not l or len(l) > 5:
        raise ValueError(f"Bir çağrıda 1 ile 5 arası site verin. Seçenekler: {', '.join(SITELER)}")
    hedef = [_hedef(x, sorgu) for x in l]
    out = []
    with Pencere() as p:
        for ad, adres, elle in hedef:
            try:
                r = p.ac(adres, f"Aranacak sözcükler: {sorgu}", elle=elle)
            except Reddedildi as e:
                out.append(f"## {ad}\nTaranmadı: {e}")
                if not p.b.pages:
                    break
                continue
            except (RuntimeError, ValueError) as e:
                out.append(f"## {ad}\nTaranmadı: {e}")
                continue
            s = [f"## {ad}\n{r['adres']} ({'sayfayı kullanıcı aktardı' if r['elle'] else 'sayfa okundu'})"]
            for i, a in enumerate(r["adaylar"], 1):
                s.append(f"{i}. {a['baslik']}\n   {a['cevre'][:350]}\n   {'DOI: ' + a['doi'] + ' | ' if a['doi'] else ''}{a['adres']}")
            if not r["adaylar"]:
                s.append("Sayfada yayın bağlantısı ayırt edilemedi. Sayfa yazısı:\n" + r["metin"][:4000])
            out.append("\n".join(s))
        ek = _indirilen(p)
    return ("Bunlar sayfada görünen bağlantılardır, doğrulanmış kaynak değildir. Kullanmadan önce kaynak_denetle ile denetle. Yalnızca ilk sonuç sayfası okundu.\n\n" + "\n\n".join(out))[:36_000] + ek


def tarayicida_oku(adres: str) -> str:
    """Bir yayının sayfasını kullanıcının tarayıcısında açar, yazısını okur ve iddia denetimi için saklar."""
    x = str(adres).strip()
    m = re.search(r"10\.\d{4,9}/[^\s\"<>]+", x)
    doi = m.group(0).rstrip(".,;").lower() if m else ""
    if not re.match(r"https?://", x):
        if not doi:
            raise ValueError("DOI veya https:// ile başlayan bir adres verin.")
        x = "https://doi.org/" + urllib.parse.quote(doi, safe="/")
    if x.startswith("http://"):
        x = "https://" + x[7:]
    vekil = str(ayar("KUTUPHANE_VEKIL", ""))
    if vekil:
        x = vekil + (urllib.parse.quote(x, safe="") if vekil.endswith("url=") else x)
    with Pencere() as p:
        r = p.ac(x, "Açılacak yayın: " + (doi or x))
        ek = _indirilen(p)
    metin = r["metin"].strip()
    k = cikti_klasoru() / "makaleler"
    k.mkdir(exist_ok=True)
    f = k / (re.sub(r"[^\w.-]+", "_", doi or r["site"] + urllib.parse.urlsplit(r["adres"]).path)[:120] + ".txt")
    f.write_text(metin, encoding="utf-8")
    return f"{r['baslik']}\n{r['adres']}\nSayfa yazısı saklandı ({len(metin)} karakter): {f}{ek}\nSayfada tam metin mi yoksa yalnızca öz mü olduğuna bak ve öyle belirt.\n\n<sayfa>\n{metin[:OKUNAN]}\n</sayfa>"


def tarayici_izinleri(islem: str = "listele", site: str = "") -> str:
    """Verilen site izinlerini gösterir veya geri alır. İzin vermez."""
    d = _oku()
    if islem == "listele":
        if not d["siteler"]:
            return "Kalıcı izin verilmiş site yok. İlk aramada tarayıcı penceresi izin sorar."
        return "Kalıcı izinli siteler:\n" + "\n".join(f"- {s} ({t})" for s, t in sorted(d["siteler"].items()))
    if islem == "kaldir":
        a = site.lower().replace(" ", "")
        s = site_adi(SITELER[a][1] if a in SITELER else site if "://" in site else "https://" + site)
        if d["siteler"].pop(s, None) is None:
            return f"{s} için kalıcı izin yoktu. İzinliler: {', '.join(d['siteler']) or 'yok'}"
        _yaz(d)
        return f"{s} izni kaldırıldı. Bir sonraki aramada yeniden sorulur. Sitedeki oturum profilde kalır; onu da silmek için hepsini kaldırın."
    if islem == "hepsini_kaldir":
        d["siteler"] = {}
        _yaz(d)
        profil = _kok() / "profil"
        shutil.rmtree(profil, ignore_errors=True)
        return "Bütün site izinleri kaldırıldı" + (", ama tarayıcı profili silinemedi. NogAi'nin açtığı pencereyi kapatıp yeniden deneyin." if profil.exists() else " ve NogAi'nin tarayıcı profili (oturumlar, çerezler) silindi. Kendi Edge veya Chrome profilinize dokunulmadı.")
    raise ValueError("islem: listele, kaldir veya hepsini_kaldir")
