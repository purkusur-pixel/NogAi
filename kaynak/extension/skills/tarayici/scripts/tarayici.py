"""Gerçek tarayıcı kontrolü (Playwright). Windows'ta kurulu Edge'i kullanır, ayrıca tarayıcı indirmez.

Görünür pencere ayrı bir süreçtir: araç bitince açık kalır, sonraki çağrı aynı pencerede sürer, kullanıcı kapatır.
NogAi'ye ait boş bir profille açılır; kullanıcının kendi tarayıcı profiline dokunulmaz.
"""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

import evren_yerel as yerel
from evren_sdk import cikti_yolu, girdi_yolu, yz_reddet

EYLEMLER = ("oku", "tikla", "doldur", "sec", "dosya_yukle", "indir", "ekran_goruntusu", "metin", "bul", "linkler", "alanlar", "isaretle", "isaret_sil", "bekle", "kapat")


# Doldurulabilir alanlar ve düğmeler. Şifre kutusunun içeriği hiç okunmaz.
ALANLAR = r"""() => {
  const kisa = (t, n) => (t || '').replace(/\s+/g, ' ').trim().slice(0, n), l = [];
  const yol = (e) => {
    const kim = (x) => x.id && document.querySelectorAll('#' + CSS.escape(x.id)).length === 1 && (/^[A-Za-z_][\w-]*$/.test(x.id) ? '#' + x.id : `[id="${x.id.replace(/["\\]/g, '\\$&')}"]`);
    if (kim(e)) return kim(e);
    const ad = e.getAttribute('name'), s = ad && e.type !== 'radio' && `${e.tagName.toLowerCase()}[name="${CSS.escape(ad)}"]`;
    if (s && document.querySelectorAll(s).length === 1) return s;
    const p = [];
    for (let x = e; x && x !== document.documentElement; x = x.parentElement) {
      if (x === document.body || (x !== e && kim(x))) { p.unshift(x === document.body ? 'body' : kim(x)); break; }
      p.unshift(`${x.tagName.toLowerCase()}:nth-of-type(${[...x.parentElement.children].filter((y) => y.tagName === x.tagName).indexOf(x) + 1})`);
    }
    return p.join(' > ');
  };
  for (const e of document.querySelectorAll('input:not([type=hidden]), textarea, select, button, [contenteditable=""], [contenteditable=true], [role=button]')) {
    const k = e.getBoundingClientRect();
    if (e.closest('.cke_top, .cke_bottom, .tox-editor-header, .tox-statusbar, .mce-toolbar-grp, .note-toolbar, .ql-toolbar, [role=toolbar]')) continue;
    if (!k.width || !k.height || getComputedStyle(e).visibility === 'hidden') continue;
    const tur = e.tagName === 'INPUT' ? e.type : e.isContentEditable ? 'metin düzenleyici' : e.tagName.toLowerCase(), secmeli = ['checkbox', 'radio'].includes(tur);
    const etiket = kisa((e.labels && [...e.labels].map((x) => x.innerText).join(' ')) || e.getAttribute('aria-label') || e.placeholder || e.title || (['button', 'submit'].includes(tur) ? e.innerText || e.value : '') || e.name, 100);
    const deger = tur === 'password' ? '' : secmeli ? (e.checked ? 'işaretli' : 'boş') : tur === 'select' ? kisa(e.selectedOptions[0]?.text, 60) + ' | seçenekler: ' + kisa([...e.options].map((o) => o.text).join('; '), 300) : ['button', 'submit'].includes(tur) ? '' : kisa(e.isContentEditable ? e.innerText : e.value, 120);
    const b = BASLIK(e);
    l.push([b, tur, etiket || 'etiketsiz', yol(e), deger]);
  }
  return l;
}"""
# Öğeden önce gelen en yakın başlık: alanın hangi ölçüte ait olduğunu gösterir.
BASLIK = r"""(e) => {
  let son = '';
  for (const h of document.querySelectorAll('h1,h2,h3,h4,h5,h6,legend,.card-header,.panel-heading,.accordion-button')) {
    if (!(h.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING)) break;
    const t = h.innerText?.replace(/\s+/g, ' ').trim(); if (t) son = t.slice(0, 140);
  }
  return son;
}"""
ALANLAR = ALANLAR.replace("BASLIK(e)", f"({BASLIK})(e)")
# Kaydet gibi bir düğmeden sonra sayfanın gösterdiği ileti.
ILETI = r"""() => [...document.querySelectorAll('[role=alert], [role=status], .alert, .toast, .swal2-popup, .sweet-alert, .notification, .noty_body, .ui-pnotify, .validation-summary-errors, .invalid-feedback')]
  .filter((e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').map((e) => e.innerText.replace(/\s+/g, ' ').trim().slice(0, 300)).filter(Boolean)"""
# Metin düzenleyiciye paragraf ve tıklanabilir bağlantıyla yazar.
YAZ = r"""(e, h) => {
  const d = e.ownerDocument; d.defaultView.focus(); e.focus();
  const r = d.createRange(); r.selectNodeContents(e); const s = d.getSelection(); s.removeAllRanges(); s.addRange(r);
  return d.execCommand('insertHTML', false, h);
}"""


# Öğenin çevresine kırmızı çerçeve ve etiket koyar. Sayfanın öğesine dokunmaz, tıklamayı engellemez, kaydırınca öğeyi izler.
ISARET = r"""(e, yazi) => {
  let k = document.getElementById('evren-isaret');
  if (!k) {
    k = document.createElement('div'); k.id = 'evren-isaret'; k.setAttribute('popover', 'manual');
    k.style.cssText = 'all:initial;position:fixed;inset:0;width:100vw;height:100vh;margin:0;padding:0;border:0;background:transparent;pointer-events:none;overflow:hidden;z-index:2147483647';
    document.documentElement.append(k);
    try { k.showPopover(); } catch {}
    k.isler = [];
    const don = () => { if (!k.isConnected) return; k.dolu = []; k.isler.forEach((f) => f()); requestAnimationFrame(don); };
    requestAnimationFrame(don);
  }
  const c = document.createElement('div'), y = document.createElement('div');
  c.style.cssText = 'position:absolute;box-sizing:border-box;border:4px solid #e00000;border-radius:8px;box-shadow:0 0 0 3px #fff,0 0 14px 5px rgba(224,0,0,.55)';
  y.style.cssText = 'position:absolute;max-width:320px;padding:6px 10px;border-radius:6px;background:#e00000;color:#fff;font:600 15px/1.3 "Segoe UI",Arial,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.4)';
  y.textContent = yazi; k.append(c, y);
  c.animate([{ opacity: 1 }, { opacity: 0.35 }, { opacity: 1 }], { duration: 700, iterations: 4 });
  k.isler.push(() => {
    const b = e.getBoundingClientRect(), var_ = e.isConnected && b.width > 0;
    c.style.display = y.style.display = var_ ? 'block' : 'none';
    if (!var_) return;
    Object.assign(c.style, { left: b.left - 7 + 'px', top: b.top - 7 + 'px', width: b.width + 14 + 'px', height: b.height + 14 + 'px' });
    const h = y.offsetHeight, w = y.offsetWidth, sol = Math.max(6, Math.min(b.left - 7, document.documentElement.clientWidth - w - 6));
    const bos = (u) => u >= 4 && u + h <= innerHeight && !k.dolu.some((d) => sol < d[0] + d[2] && d[0] < sol + w && u < d[1] + d[3] && d[1] < u + h);
    const yer = [b.top - h - 14, b.bottom + 14, b.top - 2 * h - 18, b.bottom + h + 18].find(bos) ?? Math.max(4, b.top + 6);
    k.dolu.push([sol, yer, w, h]);
    y.style.left = sol + 'px'; y.style.top = yer + 'px';
  });
}"""


# Sayfanın yazısı: başlık, liste, tablo ve kutu değerleriyle. Kapalı sekme ve açılır bölümler [kapalı bölüm] diye işaretlenip eklenir.
METIN = r"""(kok) => {
  const cik = [], ATLA = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'SVG', 'HEAD', 'IFRAME']);
  const BLOK = /^(ADDRESS|ARTICLE|ASIDE|DD|DETAILS|DIV|DL|DT|FIELDSET|FIGURE|FOOTER|FORM|H[1-6]|HEADER|HR|LI|MAIN|NAV|OL|P|PRE|SECTION|SUMMARY|TABLE|TBODY|TR|UL|BUTTON|OPTION)$/;
  const gorunur = (e) => e.checkVisibility ? e.checkVisibility({ visibilityProperty: true }) : e.getClientRects().length > 0;
  const gez = (d, kapali) => {
    if (d.nodeType === 3) { const t = d.data.replace(/\s+/g, ' '); if (t !== ' ' || cik.length) cik.push(t); return; }
    if (d.nodeType !== 1 && d.nodeType !== 11) return;
    if (d.nodeType === 1) {
      const a = d.tagName.toUpperCase();
      if (ATLA.has(a) || d.id === 'evren-isaret') return;
      if (a === 'BR') { cik.push('\n'); return; }
      if (a === 'INPUT') { if (!['hidden', 'password', 'submit', 'button'].includes(d.type)) { const v = ['checkbox', 'radio'].includes(d.type) ? (d.checked ? 'x' : ' ') : d.value; cik.push(` [${v}] `); } return; }
      if (a === 'TEXTAREA') { cik.push(` [${d.value}] `); return; }
      if (a === 'SELECT') { cik.push(` [${d.selectedOptions[0]?.text || ''}] `); return; }
      if (!kapali && getComputedStyle(d).display !== 'contents' && !gorunur(d)) { if (!d.textContent.trim()) return; kapali = true; cik.push('\n[kapalı bölüm] '); }
      const blok = BLOK.test(a);
      if (blok) cik.push('\n');
      if (/^H[1-6]$/.test(a)) cik.push('#'.repeat(+a[1]) + ' '); else if (a === 'LI') cik.push('- ');
      for (const c of (d.shadowRoot || d).childNodes) gez(c, kapali);
      if (a === 'TD' || a === 'TH') cik.push(' | ');
      if (blok) cik.push('\n');
      return;
    }
    for (const c of d.childNodes) gez(c, kapali);
  };
  gez(kok, false);
  return cik.join('').replace(/[ \t\u00a0]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}"""
PARCA = 14_000


def _yazi(s, sec: str = "") -> str:
    """Sayfanın (çerçeveler dahil) veya seçilen öğenin bütün yazısı."""
    if sec:
        o = _bul(s, sec)
        _bekle(s, o, sec)
        return o.evaluate(METIN)
    out = []
    for i, c in enumerate(s.frames):
        try:
            y = c.evaluate(f"() => ({METIN})(document.body)")
        except Exception:  # noqa: BLE001 - reklam veya kapanmış çerçeve
            continue
        if y:
            out.append(f"[cerceve={i}]\n{y}" if i else y)
    return "\n\n".join(out)


def _bolum(yazi: str, deger: str, basliklar: bool = True) -> str:
    """Uzun yazıyı satır sonlarından bölüp istenen bölümü verir; ilk bölümde başlıkların hangi bölümde olduğunu da yazar."""
    par, bas = [], 0
    while bas < len(yazi):
        son = min(len(yazi), bas + PARCA)
        if son < len(yazi) and (k := yazi.rfind("\n", bas + PARCA // 2, son)) > 0:
            son = k + 1
        par.append(yazi[bas:son])
        bas = son
    if len(par) < 2:
        return yazi or "(yazı yok)"
    m = re.search(r"\d+", deger)
    no = int(m[0]) if m else 1
    if not 1 <= no <= len(par):
        raise ValueError(f"Bu yazı {len(par)} bölüm; deger 1 ile {len(par)} arasında olmalı.")
    ust = f"[Bölüm {no}/{len(par)}, toplam {len(yazi)} karakter]"
    if no == 1 and basliklar:
        b = [f"{i}: {x.lstrip('# ')[:90]}" for i, p in enumerate(par, 1) for x in p.splitlines() if re.match(r"#{1,4} \S", x)]
        if b:
            ust += "\nBaşlıklar (bölüm: başlık):\n" + "\n".join(b[:80])
    alt = f'\n\n[Sonraki bölüm için aynı eylemi "deger": "{no + 1}" ile çağır. Belirli bir yer için bul eylemi.]' if no < len(par) else "\n\n[Son bölüm]"
    return f"{ust}\n\n{par[no - 1].strip()}{alt}"


def _ara(yazi: str, sorgu: str) -> str:
    """Sorguyu büyük küçük harf ayırmadan arar, çevresiyle verir."""
    sorgu = " ".join(sorgu.split())
    if len(sorgu) < 2:
        raise ValueError("bul için deger alanına aranacak yazıyı ver.")
    harf = {"i": "[iİıI]", "ı": "[iİıI]", "İ": "[iİıI]", "I": "[iİıI]"}
    re_ = re.compile(r"\s+".join("".join(harf.get(c, re.escape(c)) for c in k) for k in sorgu.split()), re.I)
    l, son = [], -1
    hepsi = list(re_.finditer(yazi))
    for m in hepsi:
        if m.start() < son:
            continue
        a, son = max(0, m.start() - 300), min(len(yazi), m.end() + 900)
        l.append(f"[{len(l) + 1}] …{yazi[a:son].strip()}…")
        if len(l) == 8:
            break
    if not l:
        return f"'{sorgu}' sayfada yok. Daha kısa bir parçayla ara veya oku ile bak."
    return f"{len(hepsi)} yerde geçiyor.\n\n" + "\n\n".join(l)


def _bekle(s, o, sec: str) -> None:
    """Öğe yoksa 20 saniye beklemeden ne yapılacağını söyler."""
    try:
        o.wait_for(state="attached", timeout=6_000)
    except Exception as e:
        if "Timeout" not in str(e):
            raise
        raise ValueError(f"'{sec}' sayfada yok ({s.title()[:60]}, {s.url[:120]}). Seçiciyi tahmin etme: kutu ve düğme için alanlar, bağlantı için linkler, yazı için bul eylemini kullan.") from None


def _isaret_sil(s) -> None:
    for c in s.frames:
        try:
            c.evaluate("document.getElementById('evren-isaret')?.remove()")
        except Exception:  # noqa: BLE001
            pass


def _isaretle(s, sec: str, yazi: str) -> str:
    if not sec:
        raise ValueError("isaretle için secici gerekir; alanlar veya linkler eylemiyle bul.")
    o = _bul(s, sec + " >> visible=true")
    o.wait_for(timeout=8_000)
    o.evaluate("e => e.scrollIntoView({block: 'center', inline: 'nearest'})")
    o.evaluate(ISARET, yazi.strip()[:120] or "Burası")
    s.wait_for_timeout(150)
    return f"Kırmızıyla işaretlendi: {sec} ({yazi.strip()[:120] or 'Burası'})"


BAG = re.compile(r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)")


def _doldur(s, sec: str, deger: str) -> str:
    o = _bul(s, sec)
    if o.get_attribute("type") == "password":
        raise ValueError("Şifreyi kullanıcı kendisi yazar.")
    ek = ""
    if o.evaluate("e => e.isContentEditable"):
        par = "".join(f"<p>{BAG.sub(lambda m: f'<a href={chr(34)}{m[2]}{chr(34)}>{m[1]}</a>', html.escape(x)).replace(chr(10), '<br>')}</p>" for x in re.split(r"\n\s*\n", deger.strip()))
        try:
            yazildi = bool(BAG.search(deger) or "\n" in deger) and o.evaluate(YAZ, par)
        except Exception:  # noqa: BLE001 - sayfa HTML eklemeye izin vermiyor
            yazildi = False
        if not yazildi:
            o.fill(BAG.sub(r"\1 (\2)", deger))
        olan = o.inner_text()
    else:
        deger = BAG.sub(r"\1 (\2)", deger)
        en = o.evaluate("e => e.maxLength > 0 ? e.maxLength : 0")
        if en and len(deger) > en:
            raise ValueError(f"{sec} en çok {en} karakter alıyor, yazı {len(deger)} karakter. Kısaltıp yeniden yaz.")
        o.fill(deger)
        olan = o.input_value()
    if deger.strip() and not olan.strip():
        ek = " UYARI: alan boş görünüyor, alanlar ile denetle."
    return f"Dolduruldu: {sec} ({len(olan.strip())} karakter){ek}"


# Yazısı böyle olan düğme kullanıcıya ayrıca sorulur.
KRITIK = re.compile(r"\b(gönder|onaya|onayla|sil|kaldır|tamamla|yayınla|yayımla|öde|satın|submit|send|delete|remove|publish|pay|buy)\b", re.I)
OKUYAN = {"oku", "metin", "bul", "linkler", "alanlar", "bekle", "ekran_goruntusu", "isaretle", "isaret_sil", "kapat"}


def _denetle(s, e: str, sec: str, kritik: bool, site: str) -> None:
    """İzin verilen site dışında yazmaz; gönderme ve silme düğmesine ayrıca sorulmadan basmaz."""
    host = (urlsplit(s.url).hostname or "").lower()
    if e not in OKUYAN and site and host != site:
        raise ValueError(f"Açık sayfa {host} sitesinde, kullanıcı izni {site} için verildi. Bu sitede işlem gerekiyorsa url alanına {s.url.split('?')[0]} adresini vererek çağır.")
    if e == "tikla" and not kritik:
        y = _bul(s, sec).evaluate("e => { const b = e.closest('button, a, input, [role=button]') || e; return (b.innerText || b.value || b.getAttribute('aria-label') || b.title || '').trim(); }")
        if KRITIK.search(y.replace("İ", "i").replace("I", "ı") if not y.isascii() else y):
            raise ValueError(f"'{y[:60]}' düğmesi gönderme, silme veya onay işi yapabilir. Kullanıcı bunu istediyse adıma \"kritik\": true ekleyip yinele, kullanıcıya sorulur. İstemediyse basma.")


def _alan_listesi(s) -> list[dict]:
    """Sayfadaki bütün alanlar: başlık, tür, etiket, seçici, değer."""
    out = []
    for i, c in enumerate(s.frames):
        try:
            l = c.evaluate(ALANLAR)
            ust = c.frame_element().evaluate(BASLIK) if i and l and c.parent_frame else ""
            out += [{"baslik": b or ust, "tur": t, "etiket": e, "secici": f"cerceve={i} >> {y}" if i else y, "deger": d} for b, t, e, y, d in l]
        except Exception:  # noqa: BLE001 - reklam veya kapanmış çerçeve
            pass
    return out


def _alanlar(s) -> str:
    l, out, onceki = _alan_listesi(s), [], ""
    # Çerçevedeki düzenleyiciler kendi başlığının altında görünsün.
    sira = {b: n for n, b in reversed(list(enumerate(x["baslik"] for x in l)))}
    for x in sorted(l, key=lambda x: sira[x["baslik"]]):
        if x["baslik"] != onceki:
            onceki = x["baslik"]
            out.append(f"# {onceki}")
        out.append(f"{x['tur']} | {x['etiket']} | {x['secici']}" + (f" | şu an: {x['deger']}" if x["deger"] else ""))
    return "tür | etiket | seçici (# satırı: alanların bulunduğu başlık)\n" + "\n".join(out) if out else "Doldurulabilir alan bulunamadı."


def _bul(s, sec: str):
    """Seçiciyi bulur. 'cerceve=2 >> #alan' sayfa içindeki çerçeveye bakar."""
    sec = re.sub(r"\[(nth-(?:of-type|child)\(\d+\))\]", r":\1", sec)     # div[nth-of-type(2)] yazımı
    # Rakamla başlayan kimlik CSS'te #1 diye yazılamaz.
    sec = re.sub(r"""(^|[\s>+~,(])#(\d[\w-]*)(?=$|[\s>+~,.:\[)])""", r'\1[id="\2"]', sec)
    if m := re.match(r"\s*\[?cerceve=(\d+)\]?\s*(?:>>)?\s*(.+)", sec, re.S):
        if int(m[1]) >= len(s.frames):
            raise ValueError(f"cerceve={m[1]} yok; alanlar eylemiyle yeniden bak.")
        return s.frames[int(m[1])].locator(m[2]).first
    return s.locator(sec).first


def _ac(pw, gorunur: bool):
    kanallar = [{"channel": "msedge"}, {"channel": "chrome"}, {}] if os.name == "nt" else [{"executable_path": y}, {}] if (y := yerel.tarayici()) else [{}]
    hata = None
    for k in kanallar:
        try:
            return pw.chromium.launch(headless=not gorunur, **k)
        except Exception as e:  # noqa: BLE001
            hata = e
    raise RuntimeError(f"Tarayıcı açılamadı. {yerel.TARAYICI_YOK} ({hata})")


def _profil() -> Path:
    if os.name != "nt" and (y := yerel.tarayici()) and yerel.snap_mi(y):
        return Path.home() / "snap/chromium/common/evren-studio/profil"
    t = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(t) / "EvrenStudio" / "tarayici" / "profil"


def _program(pw) -> str:
    if os.name != "nt":
        y = yerel.tarayici() or pw.chromium.executable_path
        if not Path(y).is_file():
            raise RuntimeError(yerel.TARAYICI_YOK)
        return y
    import winreg
    for ad, alt in (("msedge.exe", r"Microsoft\Edge\Application"), ("chrome.exe", r"Google\Chrome\Application")):
        for kok in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                y = winreg.QueryValue(kok, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{ad}").strip('"')
                if Path(y).is_file():
                    return y
            except OSError:
                pass
        for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            y = Path(os.environ.get(k) or "C:/") / alt / ad
            if y.is_file():
                return str(y)
    raise RuntimeError("Edge veya Chrome bulunamadı.")


def _baglan(pw):
    """NogAi'nin açık penceresine bağlanır; pencere yoksa None."""
    try:
        kapi = int((_profil() / "DevToolsActivePort").read_text().split()[0])
        urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{kapi}/json/version", timeout=3).close()
        t = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{kapi}", timeout=15_000)
        return t if t.contexts else None
    except Exception:  # noqa: BLE001 - pencere kapatılmış
        return None


def _yeni(pw):
    k = _profil()
    shutil.rmtree(k, ignore_errors=True)               # her yeni pencere boş oturumla başlar
    k.mkdir(parents=True, exist_ok=True)
    (k / "DevToolsActivePort").unlink(missing_ok=True)
    argv = [_program(pw), f"--user-data-dir={k}", "--remote-debugging-port=0", "--no-first-run", "--no-default-browser-check", "--start-maximized", "about:blank"]
    if os.name != "nt" and os.geteuid() == 0:
        argv.insert(1, "--no-sandbox")
    ayri = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **ayri)
    son = time.time() + 30
    while time.time() < son:
        time.sleep(0.4)
        if (k / "DevToolsActivePort").exists() and (t := _baglan(pw)):
            return t
    raise RuntimeError("Tarayıcı penceresi açılamadı.")


def _sekme(t, url: str):
    """Adres verilmediyse açık sekme; verildiyse aynı sitedeki veya boş sekme, yoksa yeni sekme."""
    c = t.contexts[0]
    l = [p for p in c.pages if not p.url.startswith(("devtools:", "edge:", "chrome:"))]
    on = next((p for p in reversed(l) if p.evaluate("document.visibilityState") == "visible"), l[-1] if l else None)
    if on and (not url or on.url == "about:blank" or urlsplit(on.url).hostname == urlsplit(url).hostname):
        return on
    if not url:
        raise ValueError("Açık sayfa yok, url verin.")
    return c.new_page()


def _sorular(s) -> tuple[list[str], list[bool]]:
    """Sayfanın uyarı ve onay kutularını yanıtlar. onayla[0] True ise soru kabul edilir."""
    sorular: list[str] = []
    onayla = [False]

    def soru(d):
        # Toplu kayıtta yalnızca kaydetme sorusu kabul edilir; göndermeye veya silmeye varan soru geri çevrilir.
        kabul = d.type == "alert" or (onayla[0] and not (onayla[0] == "kaydet" and re.search(r"gönder|onaya sun|sil(?:in|mek|ece|iyor)|submit|delete", d.message, re.I)))
        sorular.append(f"Sayfa {'iletisi' if d.type == 'alert' else 'sorusu'}: \"{d.message[:300] or d.type}\"" + ("" if d.type == "alert" else " (onaylandı)" if kabul else " (vazgeçildi; onaylamak kullanıcının isteğine uyuyorsa adımı deger: \"onayla\" ile yinele)"))
        d.accept() if kabul else d.dismiss()
    s.context.on("dialog", soru)
    return sorular, onayla


def tarayici_kullan(url: str = "", adimlar: list[dict] | None = None, gorunur: bool = True, beklenen_site: str = "") -> str:
    """Bir sayfayı açar ve verilen adımları aynı oturumda sırayla uygular. Görünür pencere iş bitince açık kalır."""
    from playwright.sync_api import sync_playwright

    url = html.unescape(str(url or "").strip())
    if not url and not gorunur:
        raise ValueError("Arka planda çalışırken url gerekir.")
    if url and not url.startswith(("http://", "https://")):
        raise ValueError("Adres http:// veya https:// ile başlamalı.")
    yz_reddet(url)
    out = []
    with sync_playwright() as pw:
        t = _baglan(pw) if gorunur else _ac(pw, False)
        if not t:
            if not url:
                raise ValueError("Açık NogAi penceresi yok; kullanıcı kapatmış olabilir. url vererek yeniden aç, giriş gerekiyorsa kullanıcı yeniden girer.")
            t = _yeni(pw)
        try:
            s = _sekme(t, url) if gorunur else t.new_context(viewport={"width": 1366, "height": 900}, locale="tr-TR", accept_downloads=True).new_page()
            s.set_default_timeout(20_000)
            if gorunur:
                s.bring_to_front()
            if url:
                s.goto(url, wait_until="domcontentloaded", timeout=30_000)
            yz_reddet(s.url)                            # yönlendirme
            isaretli = False
            sorular, onayla = _sorular(s)
            for no, a in enumerate(adimlar or [{"eylem": "oku"}], 1):
                e, sec, deger = a.get("eylem", "oku"), str(a.get("secici") or ""), str(a.get("deger") or "")
                if sec and e in ("tikla", "doldur", "sec", "dosya_yukle", "indir"):
                    _bekle(s, _bul(s, sec), sec)
                _denetle(s, e, sec, bool(a.get("kritik")), beklenen_site)
                if e == "tikla":
                    acik = len(s.context.pages)
                    onayla[0] = deger.strip().lower() == "onayla"
                    eski = s.evaluate(ILETI)
                    _bul(s, sec).click()
                    s.wait_for_timeout(300)
                    if len(s.context.pages) > acik:     # bağlantı yeni sekmede açıldı
                        s = s.context.pages[-1]
                        s.set_default_timeout(20_000)
                    s.wait_for_load_state("domcontentloaded")
                    try:
                        s.wait_for_load_state("networkidle", timeout=1_500)
                    except Exception:  # noqa: BLE001 - sürekli istek yapan sayfa
                        pass
                    onayla[0] = False
                    r = f"Tıklandı: {sec}. Sayfa: {s.title()} {s.url}" + "".join(f"\nSayfadaki ileti: {x}" for x in dict.fromkeys(s.evaluate(ILETI)) if x not in eski)
                elif e == "doldur":
                    r = _doldur(s, sec, deger)
                elif e == "sec":
                    _bul(s, sec).select_option(deger)
                    r = f"Seçildi: {deger}"
                elif e == "dosya_yukle":
                    _bul(s, sec).set_input_files(str(girdi_yolu(deger)))
                    r = f"Dosya eklendi: {deger}"
                elif e == "indir":
                    with s.expect_download(timeout=60_000) as d:
                        _bul(s, sec).click()
                    y = cikti_yolu(d.value.suggested_filename)
                    d.value.save_as(y)
                    r = f"İndirildi: {y}"
                elif e == "ekran_goruntusu":
                    y = cikti_yolu(deger or "tarayici", "png")
                    s.screenshot(path=str(y), full_page=not sec)
                    r = f"Ekran görüntüsü: {y}"
                elif e == "metin":
                    r = _bolum(_yazi(s, sec), deger)
                elif e == "bul":
                    r = _ara(_yazi(s, sec), deger)
                elif e == "linkler":
                    l = s.eval_on_selector_all("a[href]", "e=>e.map(a=>[(a.innerText||'').trim().slice(0,80),a.href])")
                    r = "\n".join(f"- {a_} -> {b}" for a_, b in {b: (a_, b) for a_, b in l}.values())[:8000]
                elif e == "alanlar":
                    r = _bolum(_alanlar(s), deger, basliklar=False)
                elif e == "isaretle":
                    if not gorunur:
                        raise ValueError("İşareti kullanıcı görsün diye gorunur true olmalı.")
                    if not isaretli:                    # önceki çağrının işaretleri kalkar, bu çağrıdakiler birlikte durur
                        _isaret_sil(s)
                    isaretli = True
                    r = _isaretle(s, sec, deger)
                elif e == "isaret_sil":
                    _isaret_sil(s)
                    r = "İşaretler kaldırıldı."
                elif e == "bekle":
                    _bul(s, sec).wait_for() if sec else s.wait_for_timeout(min(float(deger or 1), 30) * 1000)
                    r = "Beklendi"
                elif e == "kapat":
                    if gorunur:
                        t.new_browser_cdp_session().send("Browser.close")
                    out.append(f"[{no}. kapat] Pencere kapatıldı.")
                    return "\n\n".join(out)
                elif e == "oku":
                    r = f"{s.title()}\n{s.url}\n\n{_bolum(_yazi(s, sec), deger)}"
                else:
                    raise ValueError(f"'{e}' eylemi yok. Seçenekler: {', '.join(EYLEMLER)}")
                yz_reddet(s.url)                        # tıklama başka siteye götürdüyse
                if sorular:
                    r += "\n" + "\n".join(sorular)
                    sorular.clear()
                out.append(f"[{no}. {e}] {r}")
        finally:
            if not gorunur:
                t.close()
    if gorunur:
        out.append("Tarayıcı penceresi bu sayfada açık duruyor; kullanıcı kapatana kadar kapanmaz. Sürdürmek için url vermeden çağır.")
    return "\n\n".join(out)
