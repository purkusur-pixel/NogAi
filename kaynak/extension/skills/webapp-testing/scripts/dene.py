"""Yerel sitenin gerçek tarayıcıda denenmesi (Playwright). Windows'ta kurulu Edge veya Chrome kullanılır."""
from __future__ import annotations

import ipaddress
import os
import re
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

import evren_yerel as yerel
from evren_sdk import cikti_yolu, girdi_yolu

EYLEMLER = {
    "tikla": "secici", "doldur": "secici, deger", "sec": "secici, deger", "isaretle": "secici", "tus": "deger",
    "dosya_yukle": "secici, deger", "bekle": "secici veya deger (saniye)", "git": "deger",
    "gorunur": "secici", "gizli": "secici", "metin_var": "deger", "metin_yok": "deger",
    "adres": "deger", "sayi": "secici, deger", "ekran": "deger (dosya adı)",
}
# Sayfada çalışan, yalnızca okuyan temel erişilebilirlik ve yerleşim denetimi
DENETIM = r"""() => {
  const s = [], gor = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.visibility !== 'hidden'; };
  const ad = e => { let t = e.tagName.toLowerCase(); if (e.id) t += '#' + e.id; else if (typeof e.className === 'string' && e.className.trim()) t += '.' + e.className.trim().split(/\s+/)[0]; return t; };
  if (!document.documentElement.lang) s.push('html etiketinde lang yok');
  if (document.characterSet !== 'UTF-8') s.push('sayfa UTF-8 değil (' + document.characterSet + '), Türkçe harfler bozulur: <meta charset="utf-8"> ekleyin');
  if (!document.title.trim()) s.push('sayfa başlığı (title) boş');
  if (!document.querySelector('meta[name=viewport]')) s.push('viewport etiketi yok, telefonda küçük görünür');
  const topla = (l, y) => { if (l.length) s.push(y + ': ' + l.slice(0, 5).map(ad).join(', ') + (l.length > 5 ? ` ve ${l.length - 5} tane daha` : '')); };
  topla([...document.images].filter(e => !e.hasAttribute('alt')), 'alt metni olmayan görsel');
  topla([...document.images].filter(e => e.complete && !e.naturalWidth && e.getAttribute('src')), 'yüklenmeyen görsel');
  topla([...document.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]):not([type=image]),select,textarea')].filter(e => gor(e) && !(e.labels && e.labels.length) && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !e.title), 'etiketi olmayan form alanı');
  topla([...document.querySelectorAll('button,a[href]')].filter(e => gor(e) && !(e.innerText || '').trim() && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !e.title && !e.querySelector('img[alt]:not([alt=""]),svg title')), 'adı olmayan düğme veya bağlantı');
  const idler = {}; document.querySelectorAll('[id]').forEach(e => idler[e.id] = (idler[e.id] || 0) + 1);
  const cift = Object.keys(idler).filter(k => idler[k] > 1); if (cift.length) s.push('aynı id birden çok kez: ' + cift.slice(0, 5).join(', '));
  return s; }"""


def _yerel(adres: str) -> bool:
    ana = (urlparse(adres).hostname or "").lower()
    if ana == "localhost" or ana.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(ana).is_loopback
    except ValueError:
        return False


def _ac(pw):
    hata = None
    y = "" if os.name == "nt" else yerel.tarayici()
    for k in ([{"channel": "msedge"}, {"channel": "chrome"}, {}] if os.name == "nt" else [{"executable_path": y}, {}] if y else [{}]):
        try:
            return pw.chromium.launch(headless=True, **k)
        except Exception as e:  # noqa: BLE001
            hata = e
    raise RuntimeError(f"Tarayıcı açılamadı. Edge veya Chrome kurulu mu? {hata}")


def _adim(s, a: dict) -> str:
    """Tek adımı uygular; beklenti tutmazsa AssertionError verir."""
    e, sec, deger = a.get("eylem", ""), a.get("secici", ""), str(a.get("deger", ""))
    if e not in EYLEMLER:
        raise ValueError(f"'{e}' eylemi yok. Seçenekler: {', '.join(EYLEMLER)}")
    ilk = s.locator(sec).first if sec else None
    if ilk is None and e in ("tikla", "doldur", "sec", "isaretle", "dosya_yukle", "gorunur", "gizli", "sayi"):
        raise ValueError(f"'{e}' için secici gerekli.")
    if e == "tikla":
        ilk.click()
    elif e == "doldur":
        ilk.fill(deger)
    elif e == "sec":
        ilk.select_option(deger)
    elif e == "isaretle":
        ilk.check()
    elif e == "tus":
        s.keyboard.press(deger)
    elif e == "dosya_yukle":
        ilk.set_input_files(str(girdi_yolu(deger)))
    elif e == "git":
        hedef = urljoin(s.url, deger)
        if not _yerel(hedef):
            raise ValueError("Adım dış adrese gidiyor. Bu araç yalnızca yerel siteyi dener.")
        s.goto(hedef, wait_until="load")
    elif e == "bekle":
        ilk.wait_for(state="visible") if ilk else s.wait_for_timeout(min(float(deger or 1), 30) * 1000)
    elif e == "gorunur":
        ilk.wait_for(state="visible")
    elif e == "gizli":
        ilk.wait_for(state="hidden")
    elif e == "metin_var":
        s.wait_for_function("t => document.body.innerText.includes(t)", arg=deger)
    elif e == "metin_yok":
        s.wait_for_function("t => !document.body.innerText.includes(t)", arg=deger)
    elif e == "adres":
        s.wait_for_url(lambda u: deger in u)
    elif e == "sayi":
        s.wait_for_function("([c, n]) => document.querySelectorAll(c).length === n", arg=[sec, int(deger)])
    elif e == "ekran":
        y = cikti_yolu(deger or "adim", "png")
        s.screenshot(path=str(y))
        return f"görüntü {y.name}"
    return ""


def site_dene(url: str, adimlar: list[dict] | None = None, telefon: bool = True, baglantilar: bool = False,
              ad: str = "site") -> str:
    """Sayfayı açar, adımları sırayla dener; hataları, eksikleri ve ekran görüntülerini bildirir."""
    from playwright.sync_api import Error, sync_playwright

    if not url.startswith(("http://", "https://")):
        yol = girdi_yolu(url)
        if yol.suffix.lower() not in (".html", ".htm"):
            raise ValueError("http://localhost:PORT adresi veya .html dosyası verin.")
        url = yol.as_uri()
    yerel = url.startswith("file:") or _yerel(url)
    if adimlar and not yerel:
        raise ValueError("Dış sitede tıklama ve form doldurma yapılmaz; gerçek kayıt oluşturabilir. "
                         "Adım vermeden yalnızca bakabilir veya tarayici skill'ini kullanabilirsiniz.")
    sorun, uyari, sonuc, goruntu = [], [], [], []

    def dinle(sayfa):
        sayfa.on("console", lambda m: sorun.append(f"konsol hatası: {m.text[:300]}")
                 if m.type == "error" and not m.text.startswith("Failed to load resource") else None)
        sayfa.on("pageerror", lambda h: sorun.append(f"JavaScript hatası: {str(h)[:300]}"))
        sayfa.on("requestfailed", lambda r: sorun.append(f"yüklenemedi: {r.url[:200]} ({r.failure})")
                 if "ERR_ABORTED" not in str(r.failure) else None)
        sayfa.on("response", lambda y: sorun.append(f"HTTP {y.status}: {y.url[:200]}")
                 if y.status >= 400 and not y.url.endswith("/favicon.ico") else None)

    with sync_playwright() as pw:
        t = _ac(pw)
        try:
            o = t.new_context(viewport={"width": 1366, "height": 900}, locale="tr-TR")
            s = o.new_page()
            s.set_default_timeout(8_000)
            dinle(s)
            s.on("dialog", lambda d: (uyari.append(f"sayfa iletişim kutusu açtı: {d.message[:120]}"), d.accept()))
            try:
                s.goto(url, wait_until="load", timeout=30_000)
            except Error as e:
                raise RuntimeError(f"Sayfa açılmadı: {e.message.splitlines()[0]}. Site çalışıyor mu? "
                                   "site-kur içindeki site_calistir ile başlatın.") from None
            try:
                s.wait_for_load_state("networkidle", timeout=5_000)
            except Error:
                uyari.append("ağ etkinliği 5 saniyede durmadı (canlı bağlantı olabilir)")
            baslik = s.title()
            uyari += s.evaluate(DENETIM)
            y = cikti_yolu(f"{ad}-masaustu", "png")
            s.screenshot(path=str(y), full_page=True)
            goruntu.append(y.name)

            kaldi = False
            for no, a in enumerate(adimlar or [], 1):
                tanim = " ".join(str(a.get(k)) for k in ("eylem", "secici", "deger") if a.get(k) not in (None, ""))
                if kaldi:
                    sonuc.append(f"- {no}. {tanim}: denenmedi")
                    continue
                try:
                    ek = _adim(s, a)
                    sonuc.append(f"✓ {no}. {tanim}" + (f" ({ek})" if ek else ""))
                except (Error, ValueError, FileNotFoundError) as e:
                    kaldi = True
                    y = cikti_yolu(f"{ad}-hata-adim{no}", "png")
                    s.screenshot(path=str(y))
                    sonuc.append(f"✗ {no}. {tanim}: {str(e).splitlines()[0][:200]} | sayfa: {s.url} | görüntü: {y.name}")
            s.wait_for_timeout(300)

            if telefon:
                m = t.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="tr-TR")
                c = m.new_page()
                c.goto(url, wait_until="load", timeout=30_000)
                c.wait_for_timeout(500)
                tasan = c.evaluate("""() => { const g = innerWidth, d = document.documentElement; if (d.scrollWidth <= g + 1) return null;
                  const l = [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > g + 1).slice(0, 4);
                  return d.scrollWidth + ' piksel; taşan: ' + l.map(e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '')).join(', '); }""")
                if tasan:
                    uyari.append(f"telefonda (390 piksel) yana kayıyor: {tasan}")
                y = cikti_yolu(f"{ad}-telefon", "png")
                c.screenshot(path=str(y), full_page=True)
                goruntu.append(y.name)

            if baglantilar and url.startswith("http"):
                kok = urlparse(url).netloc
                hepsi = {urldefrag(b)[0] for b in s.eval_on_selector_all("a[href]", "l => l.map(e => e.href)")}
                # çıkış ve silme gibi adreslere istek atılmaz
                ic = sorted(b for b in hepsi if urlparse(b).netloc == kok and not re.search(r"logout|cikis|çıkış|delete|sil\b|remove", b, re.I))[:50]
                kirik = []
                for b in ic:
                    try:
                        r = o.request.get(b, timeout=10_000)
                        if r.status >= 400:
                            kirik.append(f"{b} ({r.status})")
                    except Error:
                        kirik.append(f"{b} (yanıt yok)")
                sorun += [f"kırık bağlantı: {k}" for k in kirik]
                sonuc.append(f"Bağlantılar: {len(ic)} iç bağlantı denendi, {len(kirik)} kırık")
        finally:
            t.close()

    sorun = list(dict.fromkeys(sorun))
    kalan = any(x.startswith("✗") for x in sonuc)
    out = [f"SONUÇ: {'BAŞARISIZ' if sorun or kalan else 'GEÇTİ'} | {baslik or '(başlıksız)'} | {url}"]
    if sonuc:
        out.append("Adımlar:\n" + "\n".join(sonuc))
    if sorun:
        out.append(f"Hatalar ({len(sorun)}):\n" + "\n".join("- " + x for x in sorun[:25]))
    if uyari:
        out.append("Uyarılar:\n" + "\n".join("- " + x for x in dict.fromkeys(uyari)))
    out.append("Görüntüler: " + ", ".join(goruntu))
    return "\n\n".join(out)
