"""Herkese açık bir sitenin alt sayfalarını tarar, metinlerini tek dosyada saklar ve içinde kaynak adresiyle arama yapar."""
from __future__ import annotations

import html
import json
import math
import re
import time
import urllib.request
from collections import Counter
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from evren_sdk import cikti_klasoru, yz_reddet

from tarayici import METIN, _ac, _bolum

BELGE = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|zip|rar|odt)$", re.I)
ATLA = re.compile(r"\.(jpe?g|png|gif|svg|webp|ico|mp[34]|avi|mov|css|js|xml|json|exe|ics)$|logout|log-?out|cikis|signout|wp-login|/wp-admin|[?&](print|share|replytocom)=", re.I)
SURE = 480


def _sade(t: str) -> str:
    return t.translate(str.maketrans("ıİşŞğĞüÜöÖçÇâÂîÎ", "iissgguuooccaaii")).lower()


def _ev(adres: str) -> str:
    return (urlsplit(adres).hostname or "").lower().removeprefix("www.")


def _dosya(ev: str) -> Path:
    return cikti_klasoru() / f"site-{re.sub(r'[^a-z0-9.-]', '_', ev)}.json"


def _tek(adres: str) -> str:
    """Aynı sayfanın farklı yazılışlarını tek anahtarda toplar."""
    p = urlsplit(urldefrag(adres)[0])
    return f"{_ev(adres)}{re.sub(r'/(index|default)[.](php|html?|aspx?)$', '', p.path).rstrip('/')}{'?' + p.query if p.query else ''}"


def _izin(url: str):
    p, r = urlsplit(url), RobotFileParser()
    try:
        with urllib.request.urlopen(f"{p.scheme}://{p.netloc}/robots.txt", timeout=8) as y:  # noqa: S310 - http(s) denetlendi
            r.parse(y.read(200_000).decode("utf-8", "replace").splitlines())
    except Exception:  # noqa: BLE001 - robots.txt yok
        return lambda _: True
    return lambda a: r.can_fetch("*", a)


def _govde(k: dict) -> dict[str, str]:
    """Menü ve altbilgi gibi sayfaların çoğunda yinelenen satırları atar."""
    say = Counter(x for s in k["sayfalar"].values() for x in {y.strip() for y in s["yazi"].splitlines()} if x)
    sinir = max(3, len(k["sayfalar"]) * 0.5)
    return {a: "\n".join(x for x in s["yazi"].splitlines() if say[x.strip()] <= sinir).strip() for a, s in k["sayfalar"].items()}


def site_tara(url: str, en_cok: int = 200, yenile: bool = False) -> str:
    """Sitenin aynı adresteki alt sayfalarını sırayla açıp okur. Yarıda kalırsa yeniden çağrılınca sürer."""
    from playwright.sync_api import sync_playwright

    url = html.unescape(str(url).strip())
    if not url.startswith(("http://", "https://")):
        raise ValueError("Adres http:// veya https:// ile başlamalı.")
    yz_reddet(url)
    ev, en_cok = _ev(url), max(1, min(int(en_cok or 200), 500))
    d = _dosya(ev)
    k = {"site": ev, "sayfalar": {}, "belgeler": {}, "kuyruk": [url], "acilmayan": {}}
    if d.exists() and not yenile:
        k = json.loads(d.read_text("utf8"))
        if _tek(url) not in {_tek(x) for x in [*k["sayfalar"], *k["kuyruk"], *k["acilmayan"]]}:
            k["kuyruk"].insert(0, url)
    gorulen = {_tek(x) for x in [*k["sayfalar"], *k["kuyruk"], *k["acilmayan"]]}
    izin, bas, yeni = _izin(url), time.time(), 0

    def yaz():
        d.write_text(json.dumps(k, ensure_ascii=False, indent=1), "utf8")

    with sync_playwright() as pw:
        t = _ac(pw, False)
        try:
            s = t.new_context(locale="tr-TR", accept_downloads=False).new_page()
            s.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_())
            while k["kuyruk"] and len(k["sayfalar"]) < en_cok and time.time() - bas < SURE:
                a = k["kuyruk"].pop(0)
                if not izin(a):
                    k["acilmayan"][a] = "site taramaya izin vermiyor (robots.txt)"
                    continue
                try:
                    y = s.goto(a, wait_until="domcontentloaded", timeout=20_000)
                    s.wait_for_timeout(250)
                    if y and y.status >= 400:
                        raise ValueError(f"{y.status} hatası")
                    if _ev(s.url) != ev:
                        raise ValueError(f"başka siteye yönlendiriyor: {_ev(s.url)}")
                    k["sayfalar"][a] = {"baslik": s.title().strip()[:150], "yazi": s.evaluate(f"() => ({METIN})(document.body)")[:200_000]}
                    yeni += 1
                    for ad, b in s.eval_on_selector_all("a[href]", "e=>e.map(a=>[(a.innerText||a.title||a.textContent||'').trim().replace(/\\s+/g,' ').slice(0,150),a.href])"):
                        b = urldefrag(urljoin(a, b))[0]
                        if not b.startswith(("http://", "https://")):
                            continue
                        if BELGE.search(urlsplit(b).path):
                            if len(k["belgeler"]) < 3000:
                                k["belgeler"].setdefault(b, {"ad": ad or Path(urlsplit(b).path).name, "sayfa": a})
                        elif _ev(b) == ev and not ATLA.search(b) and _tek(b) not in gorulen and len(k["kuyruk"]) < 3000:
                            gorulen.add(_tek(b))
                            k["kuyruk"].append(b)
                except Exception as e:  # noqa: BLE001 - tek sayfa taramayı durdurmaz
                    k["acilmayan"][a] = str(e).splitlines()[0][:150]
                if len(k["sayfalar"]) % 10 == 0:
                    yaz()
        finally:
            yaz()
            t.close()
    if not k["sayfalar"]:
        raise RuntimeError("Siteye ulaşılamadı: " + "; ".join(f"{a}: {h}" for a, h in list(k["acilmayan"].items())[:3]))
    g = _govde(k)
    out = [f"{ev}: {len(k['sayfalar'])} sayfa okundu ({yeni} yeni), {len(k['belgeler'])} belge bağlantısı bulundu."]
    if k["kuyruk"]:
        out.append(f"{len(k['kuyruk'])} sayfa kaldı. " + ("Sürdürmek için aynı çağrıyı yinele." if len(k["sayfalar"]) < en_cok else f"Sınır {en_cok} sayfa; gerekiyorsa en_cok değerini artır."))
    else:
        out.append("Bulunan bütün alt sayfalar okundu.")
    if k["acilmayan"]:
        out.append(f"Açılmayan {len(k['acilmayan'])} adres: " + "; ".join(f"{a} ({h})" for a, h in list(k["acilmayan"].items())[:5]))
    out.append("İçinde aramak ve kanıt adresi bulmak için site_ara kullan; kaydı betikle veya komutla açma, sayfaları yeniden indirme.\n\nSayfalar (başlık | adres | karakter):")
    return "\n".join(out) + "\n" + "\n".join(f"- {s['baslik']} | {a} | {len(g[a])}" for a, s in k["sayfalar"].items())[:20_000]


def _kok(t: str) -> list[str]:
    return [x[:6] for x in re.findall(r"[a-z0-9]{3,}", _sade(t)) if x not in ("ve", "ile", "icin", "olan", "gibi", "bir")]


def site_ara(sorgular: list[str] | None = None, site: str = "", adres: str = "", bolum: int = 1) -> str:
    """Taranmış sitede arar. adres verilirse o sayfanın bütün metnini döndürür."""
    if adres:
        adres = html.unescape(adres)
    ev = _ev(adres or (site if "//" in site else f"https://{site}")) if adres or site else ""
    l = [_dosya(ev)] if ev else sorted(cikti_klasoru().glob("site-*.json"), key=lambda x: -x.stat().st_mtime)[:1]
    if not l or not l[0].exists():
        raise ValueError("Bu site henüz taranmadı; önce site_tara çağır.")
    k = json.loads(l[0].read_text("utf8"))
    g = _govde(k)
    if adres:
        a = next((x for x in g if _tek(x) == _tek(adres)), None)
        if not a:
            raise ValueError("Bu adres taranan sayfalar arasında yok.")
        return f"{k['sayfalar'][a]['baslik']}\n{a}\n\n{_bolum(g[a], str(bolum))}"
    if isinstance(sorgular, str):
        sorgular = [sorgular]
    if not sorgular:
        raise ValueError("sorgular veya adres ver.")
    say = {a: Counter(_kok(y)) for a, y in g.items()}
    bas = {a: set(_kok(k["sayfalar"][a]["baslik"])) for a in g}
    out, tam = [], set()
    for q in sorgular[:12]:
        kok = list(dict.fromkeys(_kok(q)))
        agir = {x: math.log(1 + len(g) / (1 + sum(x in c for c in say.values()))) for x in kok}
        puan = {a: sum(agir[x] * (min(c[x], 3) + 3 * (x in bas[a])) for x in kok) * sum(c[x] > 0 or x in bas[a] for x in kok) for a, c in say.items()}
        out.append(f"## {q}")
        for a in [x for x in sorted(puan, key=puan.get, reverse=True) if puan[x] > 0][:3]:
            y, sade = g[a], _sade(g[a])
            yer = [m.start() for x in kok for m in list(re.finditer(re.escape(x), sade))[:30]] or [0]
            en = max(yer, key=lambda p: sum(x in sade[p:p + 500] for x in kok))
            if len(y) <= 2500 and a not in tam:   # kısa sayfa bütünüyle verilir, ayrıca açılması gerekmez
                tam.add(a)
                out.append(f"- {k['sayfalar'][a]['baslik']}\n  {a}\n  [sayfanın tamamı] {' '.join(y.split())}")
                continue
            out.append(f"- {k['sayfalar'][a]['baslik']}\n  {a}\n  …{' '.join(y[max(0, en - 150):en + 900].split())}…")
        bel = sorted(((sum(x in _sade(b["ad"] + " " + u) for x in kok), u, b) for u, b in k["belgeler"].items()), key=lambda x: -x[0])
        out += [f"- Belge: {b['ad']} | {u} (sayfası: {b['sayfa']})" for n, u, b in bel[:4] if n >= min(2, len(kok))]
        if out[-1].startswith("## "):
            out.append("Bu konuda sitede bir şey bulunamadı.")
    return "\n".join(out)[:26_000]
