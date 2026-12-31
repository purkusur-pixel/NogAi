"""Kitapları okur: PDF, taranmış PDF, EPUB, Word, düz metin.

Her birim (sayfa veya bölüm parçası) gerçek konumuyla döner. Sayfa numarası olmayan
biçimde sayfa uydurulmaz; bölüm ve paragraf numarası verilir.
"""
from __future__ import annotations

import collections
import hashlib
import html
import posixpath
import re
import time
import urllib.parse
import zipfile
from pathlib import Path

from lxml import etree

import ortak as o

SURUM = 3
UZANTILAR = {".pdf", ".epub", ".docx", ".txt", ".md"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_XML = etree.XMLParser(resolve_entities=False, no_network=True, recover=True, huge_tree=True)


def dosya_ozeti(yol: Path) -> str:
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def kaynaklari_bul(kaynaklar, bul) -> tuple[list[Path], list[str]]:
    """Dosya ve klasör listesini okunabilir dosyalara çevirir."""
    if isinstance(kaynaklar, str):
        kaynaklar = [kaynaklar]
    yollar, uyari = [], []
    for k in kaynaklar:
        try:
            p = bul(k)
        except FileNotFoundError as e:
            uyari.append(str(e))
            continue
        if p.is_dir():
            adaylar = [x for x in sorted(p.iterdir()) if x.is_file() and not x.name.startswith(("~$", "."))]
        else:
            adaylar = [p]
        for x in adaylar:
            u = x.suffix.lower()
            if u in UZANTILAR:
                yollar.append(x)
            elif u == ".doc":
                uyari.append(f"{x.name}: eski Word biçimi okunamıyor, Word'de .docx olarak kaydedin.")
            elif not p.is_dir() or u in (".djvu", ".mobi", ".azw3", ".rtf", ".odt"):
                uyari.append(f"{x.name}: {u or 'uzantısız'} biçimi desteklenmiyor.")
    return list(dict.fromkeys(yollar)), uyari


# ------------------------------------------------------------------ metin düzeltme
def _eski_turkce(metinler: list[str]) -> list[str]:
    """Windows-1254 metnin Latin-1 sanılmasından doğan ý/þ/ð harflerini ı/ş/ğ yapar."""
    t = "".join(metinler)
    if sum(t.count(c) for c in "ýþðÝÞÐ") > 20 and sum(t.count(c) for c in "ışğİŞĞ") * 5 < sum(t.count(c) for c in "ýþðÝÞÐ"):
        h = str.maketrans("ýþðÝÞÐ", "ışğİŞĞ")
        # İzlandaca metinde bu harfler gerçektir.
        if o.dil_bul(t.translate(h)) == "tr" and sum(t.lower().count(k) for k in (" og ", " að ", " er ")) < len(t) / 400:
            return [x.translate(h) for x in metinler]
    return metinler


def _ustbilgi_sil(sayfalar: list[list[str]]) -> list[list[str]]:
    """Sayfa başında ve sonunda yinelenen satırları ve yalnız sayfa numaralarını çıkarır."""
    iz = lambda s: re.sub(r"\d+", "#", o.katla(s)).strip()
    say = collections.Counter()
    for s in sayfalar:
        say.update({iz(x) for x in s[:2] + s[-2:] if x.strip()})
    out = []
    for s in sayfalar:
        s = [x for x in s if x.strip()]
        for uc in (0, -1):
            for _ in range(2):
                if len(s) > 1 and (say[iz(s[uc])] >= 4 and len(s[uc]) < 120 or re.fullmatch(r"\W*(\d{1,4}|[ivxlc]{1,7})\W*", s[uc].strip(), re.I)):
                    s.pop(uc)
        out.append(s)
    return out


def paragraflar(satirlar: list[str]) -> str:
    """Satırları paragraflara birleştirir, satır sonu tirelerini kaldırır."""
    s = [re.sub(r"\s+", " ", x).strip() for x in satirlar]
    s = [x for x in s if x]
    if not s:
        return ""
    en = sorted(len(x) for x in s)[int(len(s) * 0.8)]
    out = [s[0]]
    for once, x in zip(s, s[1:]):
        madde = re.match(r"([•▪–*-]|\(?\d{1,2}[.)]|[a-h]\))\s+\S", x)
        kisa = len(once) < en * 0.75
        if re.search(r"[^\W\d_][-\u00ad\u2010]$", once) and x[:1].islower():
            out[-1] = out[-1][:-1] + x
        elif madde or (kisa and re.search(r"[.!?:…][\"'”’)\]]*$", once)) or (kisa and x[:1].isupper() and len(once) < 70 and once[-1:] not in ",;"):
            out.append(x)
        else:
            out[-1] += " " + x
    return "\n".join(out).replace("\u00ad", "")


def _bozuk(t: str) -> bool:
    t = re.sub(r"\s", "", t)
    if len(t) < 40:
        return False
    kotu = sum(c == "\ufffd" or "\ue000" <= c <= "\uf8ff" or ord(c) < 32 for c in t)
    return kotu > len(t) * 0.15 or sum(c.isalnum() for c in t) < len(t) * 0.45


# ------------------------------------------------------------------ PDF
def _pdf(yol: Path, ozet: str, ocr: str, son: float, istenen: set | None, izin: bool) -> dict:
    import pypdfium2 as pdfium

    try:
        pdf = pdfium.PdfDocument(str(yol))
    except pdfium.PdfiumError as e:
        raise ValueError("PDF parola korumalı veya bozuk; açılamadı." if "password" in str(e).lower() else f"PDF açılamadı: {e}") from None
    try:
        k = o.al(a := o.anahtar("pdf", SURUM, ozet))
        if not k:
            ham, etiket, eksik = [], [], []
            for i in range(len(pdf)):
                s = pdf[i]
                tp = s.get_textpage()
                m = tp.get_text_bounded().replace("\ufffe", "-").replace("\r", "")
                tp.close()
                s.close()
                if len(re.sub(r"\s", "", m)) < 30 or _bozuk(m):
                    eksik.append(i + 1)
                ham.append(m)
                etiket.append(pdf.get_page_label(i) or "")
            ham = _eski_turkce(ham)
            metin = [paragraflar(s) for s in _ustbilgi_sil([m.split("\n") for m in ham])]
            bolum = []
            try:
                for b in pdf.get_toc(max_depth=3):
                    h = b.get_dest()
                    if h and h.get_index() is not None and (b.get_title() or "").strip():
                        bolum.append([h.get_index() + 1, b.get_title().strip()[:120]])
            except Exception:  # noqa: BLE001 - içindekiler bozuksa kitap yine okunur
                pass
            k = o.koy(a, {"metin": metin, "etiket": etiket, "eksik": eksik, "bolum": sorted(bolum, key=lambda x: x[0])})
        kaynak, okunmayan, motor, onay = {}, [], "", 0
        if k["eksik"]:
            okunan, okunmayan, motor, onay = _ocr_sayfalar(pdf, ozet, [n for n in k["eksik"] if not istenen or n in istenen], ocr, son, yol.name, izin)
            for n, t in okunan.items():
                k["metin"][n - 1] = t
                kaynak[n] = "ocr"
        birimler, bas, sira = [], "", 0
        for n, t in enumerate(k["metin"], 1):
            while sira < len(k["bolum"]) and k["bolum"][sira][0] <= n:
                bas = k["bolum"][sira][1]
                sira += 1
            e = k["etiket"][n - 1].strip()
            konum = f"s. {e} (PDF sayfası {n})" if e and e != str(n) else f"PDF s. {n}"
            birimler.append({"no": n, "konum": konum, "baslik": bas, "metin": t, "ocr": n in kaynak})
        return {"birimler": birimler, "okunmayan": okunmayan, "taranmis": len(k["eksik"]), "motor": motor, "onay": onay, "birim": "sayfa"}
    finally:
        pdf.close()


def _ocr_sayfalar(pdf, ozet, nolar, ocr, son, ad, izin):
    import yaziokuma

    okunan, bekleyen = {}, []
    for n in nolar:
        t = o.al(o.anahtar("ocr", ozet, n))
        if t is None:
            bekleyen.append(n)
        elif t:
            okunan[n] = t
    if not bekleyen:
        return okunan, [], "önbellek" if okunan else "", 0

    def gorsel(n):
        s = pdf[n - 1]
        g, y = s.get_size()
        r = s.render(scale=min(200 / 72, 2500 / max(g, y)), grayscale=True).to_pil()
        s.close()
        return r

    motor, okunmayan, i, onay = None, [], 0, 0
    while i < len(bekleyen):
        if time.time() > son:
            okunmayan += bekleyen[i:]
            break
        kume = [(n, gorsel(n)) for n in bekleyen[i:i + 6]]
        i += 6
        bos = [n for n, g in kume if sum(g.histogram()[:128]) < g.width * g.height * 0.0008]   # boş sayfada OCR metin uydurabilir
        for n in bos:
            o.koy(o.anahtar("ocr", ozet, n), "")
        kume = [(n, g) for n, g in kume if n not in bos]
        if not kume:
            continue
        if motor is None:
            try:
                motor = yaziokuma.motor_sec(ocr, kume[0][1], izin)
            except yaziokuma.OnayGerekli:
                onay = len(kume) + len(bekleyen[i:])
            if not motor:
                okunmayan += [n for n, _ in kume] + bekleyen[i:]
                break
        try:
            metinler = motor.oku([g for _, g in kume])
        except Exception as e:  # noqa: BLE001 - okunan sayfalar korunur, kalan bildirilir
            print(f"{ad}: yazı okuma durdu: {e}")
            okunmayan += [n for n, _ in kume] + bekleyen[i:]
            break
        for (n, _), t in zip(kume, metinler):
            t = o.koy(o.anahtar("ocr", ozet, n), paragraflar(t.replace("\r", "").split("\n")))
            if t:
                okunan[n] = t
        print(f"{ad}: taranmış sayfa {min(i, len(bekleyen))}/{len(bekleyen)} okundu ({motor.ad})")
    return okunan, okunmayan, motor.ad if motor else "", onay


# ------------------------------------------------------------------ sayfasız biçimler
def _bol(paragraf: list[tuple[str, str, str]], sayfali: bool, sayfa_on: str) -> list[dict]:
    """(sayfa etiketi, başlık, metin) dizisini birimlere toplar."""
    out: list[dict] = []
    for i, (sayfa, bas, t) in enumerate(paragraf, 1):
        s = out[-1] if out else None
        if s and s["_s"] == sayfa and s["baslik"] == bas and (sayfali or len(s["metin"]) + len(t) < 3000):
            s["metin"] += "\n" + t
            s["_b"] = i
        else:
            out.append({"no": len(out) + 1, "_s": sayfa, "_a": i, "_b": i, "baslik": bas, "metin": t, "ocr": False})
    for b in out:
        s, x, y = b.pop("_s"), b.pop("_a"), b.pop("_b")
        b["konum"] = f"{sayfa_on} {s}" if sayfali and s else f"paragraf {x}" + (f"-{y}" if y > x else "")
    return out


def _docx(yol: Path) -> dict:
    with zipfile.ZipFile(yol) as z:
        kok = etree.fromstring(z.read("word/document.xml"), _XML)
        for f in list(kok.iter("{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback")):
            f.getparent().remove(f)          # metin kutusunun eski biçimdeki ikinci kopyası
        stil = {}
        if "word/styles.xml" in z.namelist():
            for s in etree.fromstring(z.read("word/styles.xml"), _XML).iter(W + "style"):
                ad = s.find(W + "name")
                stil[s.get(W + "styleId")] = (ad.get(W + "val") if ad is not None else "").lower()
    kirilma = kok.find(f".//{W}lastRenderedPageBreak") is not None
    sayfa, bas, out = 1, "", []
    for p in kok.iter(W + "p"):
        if any(x.tag == W + "p" for x in p.iterancestors()):
            continue                       # metin kutusu: dış paragrafla birlikte okunur
        parca, ilk = [], sayfa
        for x in p.iter():
            if kirilma and x.tag == W + "lastRenderedPageBreak":
                if not "".join(parca).strip():
                    ilk = sayfa + 1
                sayfa += 1
            elif x.tag == W + "t":
                parca.append(x.text or "")
            elif x.tag in (W + "tab", W + "br", W + "cr"):
                parca.append(" ")
        t = re.sub(r"[ \t\xa0]+", " ", "".join(parca)).strip()
        if not t:
            continue
        ps = p.find(f"{W}pPr/{W}pStyle")
        if ps is not None and re.match(r"(heading|başlık) \d", stil.get(ps.get(W + "val"), "")):
            bas = t[:120]
        out.append((str(ilk), bas, t))
    return {"birimler": _bol(out, kirilma, "Word sayfası (yaklaşık)"), "birim": "sayfa" if kirilma else "paragraf"}


_BLOK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote", "td", "th", "dt", "dd", "figcaption", "pre", "div", "section", "article", "body"}


def _epub(yol: Path) -> dict:
    with zipfile.ZipFile(yol) as z:
        adlar = set(z.namelist())
        if "META-INF/encryption.xml" in adlar and re.search(rb"xmlenc#aes|xmlenc#kw|adept|rights", z.read("META-INF/encryption.xml")):
            raise ValueError("EPUB kopya korumalı (DRM); okunamaz.")
        kap = etree.fromstring(z.read("META-INF/container.xml"), _XML)
        opf_ad = kap.find(".//{*}rootfile").get("full-path")
        opf = etree.fromstring(z.read(opf_ad), _XML)
        dosya = {i.get("id"): i.get("href") for i in opf.iterfind(".//{*}manifest/{*}item")}
        out, bas, sayfa, sayfali = [], "", "", False
        for r in opf.iterfind(".//{*}spine/{*}itemref"):
            ad = posixpath.normpath(posixpath.join(posixpath.dirname(opf_ad), urllib.parse.unquote(dosya.get(r.get("idref"), ""))))
            if ad not in adlar or r.get("linear") == "no":
                continue
            ham = re.sub(r"&(?!amp;|lt;|gt;|quot;|apos;|#)(\w+);", lambda m: html.unescape(m[0]), z.read(ad).decode("utf-8-sig", "replace"))
            govde = etree.fromstring(ham.encode("utf-8"), etree.XMLParser(resolve_entities=False, no_network=True, recover=True, huge_tree=True, encoding="utf-8"))
            govde = govde.find(".//{*}body") if govde is not None else None
            if govde is None:
                continue
            tampon, ilk = [], sayfa

            def bitir(etiket=""):
                nonlocal tampon, bas, ilk
                t = re.sub(r"\s+", " ", "".join(tampon)).strip()
                tampon = []
                if t:
                    if re.fullmatch(r"h[1-4]", etiket):
                        bas = t[:120]
                    out.append((ilk, bas, t))
                ilk = sayfa

            def gez(e):
                nonlocal sayfa, sayfali, ilk
                if not isinstance(e.tag, str):
                    if e.tail:
                        tampon.append(e.tail)
                    return
                et = etree.QName(e).localname
                tur = " ".join(v for k, v in e.attrib.items() if k.endswith("type") or k == "role")
                if "pagebreak" in tur:
                    no = e.get("title") or e.get("aria-label") or "".join(e.itertext()).strip() or re.sub(r"^\D+", "", e.get("id") or "")
                    if no:
                        sayfa, sayfali = no.strip(), True
                        if not "".join(tampon).strip():
                            ilk = sayfa
                elif et not in ("script", "style", "nav"):
                    blok = et in _BLOK
                    if blok:
                        bitir()
                    tampon.append(e.text or "")
                    if et == "br":
                        tampon.append(" ")
                    for c in e:
                        gez(c)
                    if blok:
                        bitir(et)
                tampon.append(e.tail or "")

            gez(govde)
            bitir()
    return {"birimler": _bol(out, sayfali, "s."), "birim": "sayfa" if sayfali else "paragraf"}


def _duz(yol: Path) -> dict:
    ham = yol.read_bytes()
    for k in ("utf-8-sig", "cp1254"):
        try:
            t = ham.decode(k)
            break
        except UnicodeDecodeError:
            t = ham.decode("latin-1")
    out, bas = [], ""
    for p in re.split(r"\n\s*\n|\r\n\s*\r\n", t):
        p = re.sub(r"\s+", " ", p).strip()
        if p.startswith("#"):
            bas = p.lstrip("# ")[:120]
        if p:
            out.append(("", bas, p))
    return {"birimler": _bol(out, False, ""), "birim": "paragraf"}


def oku(yol: Path, ocr: str = "otomatik", son: float = 0, sayfalar: set | None = None, izin: bool = False) -> dict:
    ozet, u = dosya_ozeti(yol), yol.suffix.lower()
    if u == ".pdf":
        k = _pdf(yol, ozet, ocr, son or time.time() + 3000, sayfalar, izin)
    else:
        k = o.al(a := o.anahtar("kitap", SURUM, u, ozet)) or o.koy(a, {".epub": _epub, ".docx": _docx}.get(u, _duz)(yol))
    ornek = " ".join(b["metin"] for b in k["birimler"][len(k["birimler"]) // 4:] if b["metin"])[:40000]
    return {"okunmayan": [], "taranmis": 0, "motor": "", "onay": 0, **k, "ad": yol.stem, "dosya": str(yol), "ozet": ozet,
            "dil": o.dil_bul(ornek or " ".join(b["metin"] for b in k["birimler"]))}
