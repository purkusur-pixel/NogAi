"""PDF'ten Word, PowerPoint, metin ve görsel."""
from __future__ import annotations

import io
import re

from ortak import MM, Sayfa, Satir, ad_sec, cikti_yolu, kisa, pdf_ac, pdfium, satirlar, sayfa_sec, yatay, yeni_klasor

XML_KOTU = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]")
MADDE = re.compile(r"^\s*([•●▪■◦○‣–\uf0b7\uf0a7]|[-*](?=\s)|\(?\d{1,2}[.)](?=\s)|\(?[a-zçğıöşü]\)(?=\s))\s*")


# ---------- akan metin çözümlemesi ----------

TIRELI: set[str] = set()


class Paragraf:
    def __init__(self, satir, sutun):
        self.ss, self.sutun, self.no = [satir], sutun, 0

    @property
    def punto(self):
        return max(((s.punto, len(s.hs)) for s in self.ss), key=lambda a: a[1])[0]

    def parcalar(self):
        out = []
        for i, s in enumerate(self.ss):
            ps = [list(p) for p in s.parcalar()]
            if not ps:
                continue
            if out:
                son = out[-1][0].rstrip()
                if re.search(r"[^\W\d_]-$", son) and ps[0][0][:1].isalpha():
                    # Belgede başka yerde tireli geçen kelimenin tiresi kalır (trauma-informed)
                    kelime = (re.search(r"[^\W\d_]+-$", son)[0] + re.match(r"[^\W\d_]+", ps[0][0])[0]).casefold()
                    out[-1][0] = son[:-1] if ps[0][0][0].islower() and kelime not in TIRELI else son
                elif not son.endswith(("/", "–")):
                    out[-1][0] = son + " "
            for p in ps:
                if out and out[-1][1] == p[1]:
                    out[-1][0] += p[0]
                else:
                    out.append(p)
        if out:
            out[0][0], out[-1][0] = out[0][0].lstrip(), out[-1][0].rstrip()
        return [(XML_KOTU.sub("", a), b) for a, b in out if a]

    def metin(self):
        return "".join(a for a, _ in self.parcalar())


def _bitistir(ss):
    """Aynı taban çizgisinde bölünmüş (iki yana yaslı veya sekmeli) parçaları tek satır yapar."""
    out = []
    for s in ss:
        if out and abs(out[-1].taban - s.taban) < 1 and s.x0 >= out[-1].x0:
            out[-1] = Satir(out[-1].hs + s.hs)
        else:
            out.append(s)
    return out


def _oluk(ss, en):
    """İki sütunlu sayfada sütun arasındaki boşluğun ortasını bulur; yoksa None."""
    if len(ss) < 12:
        return None
    en_iyi = None
    for x in range(int(en * 0.24), int(en * 0.76), 3):
        sol = [s for s in ss if s.x1 <= x + 1]
        sag = [s for s in ss if s.x0 >= x - 1]
        kes = len(ss) - len(sol) - len(sag)
        if min(len(sol), len(sag)) < 6 or kes > 0.35 * len(ss):
            continue
        # Sıra numarası, tarih gibi dar şeritler sütun değildir
        if x - min(s.x0 for s in sol) < 0.17 * en or max(s.x1 for s in sag) - x < 0.17 * en:
            continue
        # Kısa hücrelerden oluşan çerçevesiz tablo sütun sanılmasın
        dolu = lambda g, a, b: (lambda w: w[len(w) // 2] > 0.55 * (b - a))(sorted(s.x1 - s.x0 for s in _bitistir(g)))
        if not dolu(sol, min(s.x0 for s in sol), x) or not dolu(sag, x, max(s.x1 for s in sag)):
            continue
        if en_iyi is None or kes < en_iyi[0]:
            en_iyi = [kes, x, x]
        elif kes == en_iyi[0]:
            en_iyi[2] = x
    return (en_iyi[1] + en_iyi[2]) / 2 if en_iyi else None


def _sirala(ss, en):
    """Okuma sırası: [(satır, sütun sınırları)]"""
    x = _oluk(ss, en)
    if x is None:
        return [(s, 0) for s in _bitistir(ss)]
    out, sol, sag = [], [], []

    def bosalt():
        out.extend((s, 1) for s in _bitistir(sol))
        out.extend((s, 2) for s in _bitistir(sag))
        sol.clear(), sag.clear()

    for s in ss:
        if s.x1 <= x + 1:
            sol.append(s)
        elif s.x0 >= x - 1:
            sag.append(s)
        else:
            bosalt()
            out.append((s, 0))
    bosalt()
    return out


def _tablolar(plumb, sf):
    """Çizgili tablolar: [(kutu, sütun sayısı, [(satır, sütun, satır sayısı, sütun sayısı, kutu)])]"""
    out = []
    try:
        ox, oy = plumb.bbox[0], plumb.bbox[1]
        bulunan = plumb.find_tables()
    except Exception:  # noqa: BLE001 - tablo bulunamazsa metin olarak kalır
        return out
    for t in bulunan:
        hc = [(a - ox, b - oy, c - ox, d - oy) for a, b, c, d in t.cells]
        if len(hc) < 4:
            continue

        def grup(v):
            g = []
            for a in sorted(v):
                if not g or a - g[-1] > 3:
                    g.append(a)
            return g

        xs, ys = grup([c[0] for c in hc] + [c[2] for c in hc]), grup([c[1] for c in hc] + [c[3] for c in hc])
        yak = lambda v, a: min(range(len(v)), key=lambda i: abs(v[i] - a))
        if len(xs) < 3 or len(ys) < 3 or len(xs) > 60:
            continue
        hucre, dolu = [], set()
        for c in hc:
            r, k, r2, k2 = yak(ys, c[1]), yak(xs, c[0]), yak(ys, c[3]), yak(xs, c[2])
            kare = {(a, b) for a in range(r, r2) for b in range(k, k2)}
            if not kare or kare & dolu:
                continue
            dolu |= kare
            hucre.append((r, k, r2 - r, k2 - k, c))
        out.append(((xs[0], ys[0], xs[-1], ys[-1]), xs, len(ys) - 1, hucre))
    return out


def _icinde(h, k, pay=0.0):
    x, y = (h.x0 + h.x1) / 2, h.taban - h.punto * 0.3
    return k[0] - pay <= x <= k[2] + pay and k[1] - pay <= y <= k[3] + pay


def _sekiller(sf, tablo_kutulari):
    """Görsel ve çizim kümelerinin kutuları (tam sayfa zeminler ve ince çizgiler dışında)."""
    import pypdfium2.raw as r

    kutular = []
    for o in sf.s.get_objects(max_depth=1):
        if o.type == r.FPDF_PAGEOBJ_TEXT:
            continue
        try:
            k = sf.dik(*o.get_bounds())
        except Exception:  # noqa: BLE001
            continue
        k = (max(0, k[0]), max(0, k[1]), min(sf.en, k[2]), min(sf.boy, k[3]))
        g, b = k[2] - k[0], k[3] - k[1]
        resim = o.type == r.FPDF_PAGEOBJ_IMAGE
        if g < 0 or b < 0 or g * b > 0.8 * sf.en * sf.boy or (not resim and g > 0.7 * sf.en and b < 3):
            continue
        if any(k[0] >= t[0] - 4 and k[1] >= t[1] - 4 and k[2] <= t[2] + 4 and k[3] <= t[3] + 4 for t in tablo_kutulari):
            continue
        kutular.append([*k, resim, 1])
    if len(kutular) > 3000:
        kutular = [k for k in kutular if k[4]]
    kume = []
    for k in sorted(kutular):
        k = list(k)
        i = 0
        while i < len(kume):
            m = kume[i]
            if k[0] <= m[2] + 6 and m[0] <= k[2] + 6 and k[1] <= m[3] + 6 and m[1] <= k[3] + 6:
                k = [min(k[0], m[0]), min(k[1], m[1]), max(k[2], m[2]), max(k[3], m[3]), k[4] or m[4], k[5] + m[5]]
                kume.pop(i)
                i = 0
            else:
                i += 1
        kume.append(k)
    return [tuple(k[:4]) for k in kume if (k[4] and k[2] - k[0] > 12 and k[3] - k[1] > 12)
            or (k[5] >= 6 and k[2] - k[0] > 60 and k[3] - k[1] > 50)]


def _bloklar(pdf, secim, sekil=True, tablo=True):
    """Seçilen sayfaların akışını döndürür: ('p', Paragraf) ('t', tablo, sayfa) ('g', PIL, genişlik) ('s', sayfa dizini)"""
    import pdfplumber

    from ortak import baytlar

    d = pdfium(pdf)
    pl = pdfplumber.open(io.BytesIO(baytlar(pdf))) if tablo else None
    sayfalar, bos = [], []
    for sira, i in enumerate(secim):
        sf = Sayfa(d, i)
        hs = [h for h in sf.harfler() if h.x1 > 0 and h.y1 > 0 and h.x0 < sf.en and h.y0 < sf.boy]
        import pypdfium2.raw as r
        yol = sum(1 for _ in sf.s.get_objects(filter=[r.FPDF_PAGEOBJ_PATH], max_depth=3)) if tablo else 0
        tb = _tablolar(pl.pages[i], sf) if yol >= 4 else []
        if tb:
            tb = [t for t in tb if sum(any(_icinde(h, c[4]) and not h.ch.isspace() for h in hs) for c in t[3]) >= 3]
        if pl:
            pl.pages[i].close()
        sek = _sekiller(sf, [t[0] for t in tb]) if sekil else []
        hs_ak = [h for h in hs if not any(_icinde(h, t[0], 1) for t in tb) and (h.gizli or not any(_icinde(h, k) for k in sek))]
        ss = satirlar(hs_ak, 0.8)
        if not ss and not tb:
            bos.append(i)
        ogeler = [(s.y0, "p", s, st) for s, st in _sirala(ss, sf.en)]
        # Tablo ve şekiller, kendilerinden sonra gelen ilk aynı sütun satırının önüne girer.
        ust = [(t[0], "t", (t, [h for h in hs if _icinde(h, t[0], 1)])) for t in tb]
        if sek:
            im = sf.goruntu(200)
            o = 200 / 72
            ust += [(k, "g", (im.crop(tuple(int(v * o) for v in k)), k[2] - k[0])) for k in sek]
        for k, tur, veri in sorted(ust, key=lambda a: a[0][1]):
            yer = len(ogeler)
            for j, (_, tt, s, st) in enumerate(ogeler):
                if tt == "p" and s.taban > k[1] and min(s.x1, k[2]) - max(s.x0, k[0]) > 0:
                    yer = j
                    break
            ogeler.insert(yer, (k[1], tur, veri, 0))
        sayfalar.append((i, sf.en, sf.boy, ogeler, ss))
        sf.s.close()
        if sira % 25 == 24:
            print(f"{sira + 1}/{len(secim)} sayfa çözümlendi")
    return sayfalar, bos


def _tekrar(sayfalar):
    """Her sayfada yinelenen üst ve alt bilgi satırları."""
    say = {}
    ham = lambda s: re.sub(r"\d+", "#", s.metin())

    def kenar(ss, boy):
        ts = sorted({round(s.taban) for s in ss})
        return [s for s in ss if (s.y1 < boy * 0.1 and round(s.taban) in ts[:2]) or (s.y0 > boy * 0.9 and round(s.taban) in ts[-2:])]

    for _, _, boy, _, ss in sayfalar:
        for a in {(ham(s), round(s.taban / 6)) for s in kenar(ss, boy)}:
            say[a] = say.get(a, 0) + 1
    esik = max(3, len(sayfalar) * 0.4)
    gider = {a[0] for a, n in say.items() if n >= esik}
    return {id(s) for _, _, boy, _, ss in sayfalar for s in kenar(ss, boy) if ham(s) in gider}


def _akis(pdf, secim, sekil=True):
    sayfalar, bos = _bloklar(pdf, secim, sekil)
    at = _tekrar(sayfalar)
    TIRELI.update(k.casefold() for *_, ss in sayfalar for s in ss for k in re.findall(r"[^\W\d_]+-[^\W\d_]+", s.metin()))
    boy_say = {}
    for *_, ss in sayfalar:
        for s in ss:
            boy_say[s.punto] = boy_say.get(s.punto, 0) + len(s.hs)
    govde = max(boy_say, key=boy_say.get) if boy_say else 11
    akis = []
    for no, en, boy, ogeler, ss in sayfalar:
        sinir = {}
        for _, tur, s, st in ogeler:
            if tur == "p" and id(s) not in at:
                a = sinir.setdefault(st, [s.x0, s.x1])
                a[0], a[1] = min(a[0], s.x0), max(a[1], s.x1)
        akis.append(("s", no))
        once = None
        for _, tur, s, st in ogeler:
            if tur != "p":
                akis.append((tur, s))
                once = None
                continue
            if id(s) in at:
                continue
            sol, sag = sinir[st]
            son = once.ss[-1] if once else None
            ara = s.taban - son.taban if son else 0
            ayni = son and once.sutun == st and abs(son.punto - s.punto) < 0.8
            kalin = lambda t: all(h.kalin for h in t.hs if not h.ch.isspace())
            surer = (ayni and 0 < ara < 1.95 * s.punto and son.x1 > sag - 0.13 * (sag - sol) and not MADDE.match(s.metin())
                     and s.x0 - sol < 0.5 * (sag - sol) and kalin(son) == kalin(s)
                     and not (s.x0 > son.x0 + 0.9 * s.punto and len(once.ss) > 1))
            # Birkaç satıra yayılan başlık tek paragraftır
            surer = surer or bool(ayni and s.punto >= govde * 1.12 and 0 < ara < 1.45 * s.punto and kalin(son) == kalin(s) and son.hs[0].renk == s.hs[0].renk)
            # Paragraf sonraki sütunda veya sayfada sürüyor
            if not surer and once is None or (once and once.sutun != st):
                onceki = next((a[1] for a in reversed(akis) if a[0] != "s"), None) if akis else None
                if isinstance(onceki, Paragraf) and akis[-1][0] in ("s", "p") and s.metin()[:1].islower() \
                        and abs(onceki.punto - s.punto) < 0.8 and not re.search(r"[.!?:]$", onceki.metin()):
                    onceki.ss.append(s)
                    once = onceki
                    once.sutun = st
                    continue
            if surer:
                once.ss.append(s)
                continue
            once = Paragraf(s, st)
            once.no, once.sinir = no, (sol, sag)
            akis.append(("p", once))
    # Başlık düzeyleri: gövdeden büyük puntolar, sonra kısa ve kalın satırlar
    ps = [a[1] for a in akis if a[0] == "p"]
    buyuk = sorted({p.punto for p in ps if p.punto >= govde * 1.12 and len(p.metin()) < 200}, reverse=True)
    duzey, son = {}, None
    for b in buyuk:
        if son is None or son - b > 0.8:
            duzey[b] = min(4, len(set(duzey.values())) + 1)
        else:
            duzey[b] = duzey[son]
        son = b
    for p in ps:
        m = p.metin()
        p.duzey = 0
        if not re.search(r"[^\W\d_]{2}", m) or MADDE.match(m) and p.punto < govde * 1.12:
            if not re.match(r"^\d+(\.\d+)*\.?\s+\S", m):
                continue
        if p.punto in duzey and len(m) < 200:
            p.duzey = duzey[p.punto]
        elif len(m) < 120 and len(p.ss) <= 2 and not m.endswith((".", ",", ";")) and all(b[2] for a, b in p.parcalar() if a.strip()):
            p.duzey = min(4, len(set(duzey.values())) + 1)
    return akis, govde, sayfalar, bos, len(at)


# ---------- Word ----------

def _run(par, metin, b, govde_font=None, acik_atla=True):
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    font, punto, kalin, italik, renk, simge = b
    r = par.add_run(XML_KOTU.sub("", metin))
    r.font.name = font
    rf = r._element.get_or_add_rPr().get_or_add_rFonts()
    for k in ("w:cs", "w:eastAsia"):
        rf.set(qn(k), font)
    if punto:
        r.font.size = Pt(max(4, min(200, round(punto / (0.62 if simge else 1) * 2) / 2)))
    r.bold, r.italic = kalin or None, italik or None
    c = tuple(int(renk[i:i + 2], 16) for i in (0, 2, 4))
    if sum(c) > 90 and not (acik_atla and sum(c) > 600):
        r.font.color.rgb = RGBColor(*c)
    if simge:
        setattr(r.font, "superscript" if simge > 0 else "subscript", True)
    return r


def _word_akis(pdf, secim, hedef):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH as H
    from docx.shared import Pt

    akis, govde, sayfalar, bos, at = _akis(pdf, secim)
    doc = Document()
    b = doc.sections[0]
    en, boy = sayfalar[0][1], sayfalar[0][2]
    b.page_width, b.page_height = Pt(en), Pt(boy)
    sol = min([s.x0 for *_, ss in sayfalar for s in ss] or [60])
    sag = en - max([s.x1 for *_, ss in sayfalar for s in ss] or [en - 60])
    b.left_margin, b.right_margin = Pt(max(30, min(90, sol))), Pt(max(30, min(90, sag)))
    b.top_margin = b.bottom_margin = Pt(60)
    yazi = en - b.left_margin.pt - b.right_margin.pt
    doc.styles["Normal"].paragraph_format.space_after = Pt(6)
    doc.styles["Normal"].font.size = Pt(govde)
    tablo = resim = 0
    for tur, v in akis:
        if tur == "p":
            ps = v.parcalar()
            if not ps:
                continue
            m = MADDE.match(ps[0][0])
            if v.duzey:
                par = doc.add_heading(level=v.duzey)
                par.paragraph_format.space_before, par.paragraph_format.space_after = Pt(10), Pt(4)
            elif m:
                sira = m[1].strip("(").rstrip(".)").isdigit()
                par = doc.add_paragraph(style=None if sira or m[1][:1].isalpha() else "List Bullet")
                if not (sira or m[1][:1].isalpha()):
                    ps[0] = (ps[0][0][m.end():], ps[0][1])
                else:
                    par.paragraph_format.left_indent, par.paragraph_format.first_line_indent = Pt(18), Pt(-18)
            else:
                par = doc.add_paragraph()
            sl, sg = v.sinir
            ilk = v.ss[0]
            bs, bg = ilk.x0 - sl, sg - ilk.x1
            if not m and v.sutun == 0 and bs > 15 and abs(bs - bg) < 0.12 * (sg - sl):
                par.alignment = H.CENTER
            elif not m and not v.duzey and len(v.ss) >= 3 and all(abs(s.x1 - v.ss[0].x1) < 2 for s in v.ss[:-1]):
                par.alignment = H.JUSTIFY
            if not m and not v.duzey and len(v.ss) > 1 and 5 < v.ss[0].x0 - v.ss[1].x0 < 60 and par.alignment != H.CENTER:
                par.paragraph_format.first_line_indent = Pt(v.ss[0].x0 - v.ss[1].x0)
            for a, bc in ps:
                _run(par, a, bc)
        elif tur == "t":
            (kutu, xs, satir, hucre), hs = v
            t = doc.add_table(rows=satir, cols=len(xs) - 1, style="Table Grid")
            t.autofit = False
            olcek = min(1, yazi / (xs[-1] - xs[0]))
            for k in range(len(xs) - 1):
                for c in t.columns[k].cells:
                    c.width = Pt((xs[k + 1] - xs[k]) * olcek)
            for r, k, rs, ks, kt in hucre:
                c = t.cell(r, k)
                if rs > 1 or ks > 1:
                    c = c.merge(t.cell(min(satir, r + rs) - 1, k + ks - 1))
                ss = satirlar([h for h in hs if _icinde(h, kt)], 50)
                par = c.paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                for j, s in enumerate(ss):
                    if j:
                        par.add_run(" ")
                    for a, bc in s.parcalar():
                        _run(par, a, bc)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            tablo += 1
        elif tur == "g":
            im, g = v
            bb = io.BytesIO()
            im.save(bb, "PNG")
            bb.seek(0)
            doc.add_picture(bb, width=Pt(min(g, yazi)))
            resim += 1
    doc.save(hedef)
    return bos, f"{tablo} tablo, {resim} görsel aktarıldı" + (f"; yinelenen {at} üst/alt bilgi satırı çıkarıldı" if at else "")


# ---------- düzeni koruyan katman (Word ve PowerPoint) ----------

def _katman(sf: Sayfa, dpi):
    """Yatay metni gizlenmiş sayfa zemini ile üstüne konacak satırlar. Yöntem pdf-sunucu'dan (MIT) uyarlandı."""
    import pypdfium2.raw as r

    hs = [h for h in sf.harfler() if not h.gizli]
    for o in sf.s.get_objects(filter=[r.FPDF_PAGEOBJ_TEXT], max_depth=15):
        import ctypes
        m = r.FS_MATRIX()
        r.FPDFPageObj_GetMatrix(o.raw, ctypes.byref(m))
        import math
        if yatay(type("A", (), {"aci": (math.degrees(math.atan2(m.b, m.a)) - sf.don) % 360})):
            r.FPDFTextObj_SetTextRenderMode(o.raw, r.FPDF_TEXTRENDERMODE_INVISIBLE)
    im = sf.goruntu(dpi)
    bos = all(a >= 250 for a, _ in im.getextrema())
    return (None if bos else im), satirlar(hs)


def _png_jpg(im):
    a, b = io.BytesIO(), io.BytesIO()
    im.save(a, "PNG")
    if a.tell() > 400_000:
        im.save(b, "JPEG", quality=88)
        if b.tell() < a.tell() * 0.6:
            a = b
    a.seek(0)
    return a


def _word_duzen(pdf, secim, hedef, dpi):
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.enum.text import WD_LINE_SPACING, WD_TAB_ALIGNMENT
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls
    from docx.shared import Emu, Pt

    d, doc, bos = pdfium(pdf), Document(), []
    doc.styles["Normal"].paragraph_format.space_after = Pt(0)
    doc._body._element.remove(doc.paragraphs[0]._element) if doc.paragraphs else None
    for sira, i in enumerate(secim):
        sf = Sayfa(d, i)
        zemin, ss = _katman(sf, dpi)
        if not ss:
            bos.append(i)
        b = doc.sections[0] if sira == 0 else doc.add_section(WD_SECTION.NEW_PAGE)
        b.orientation = WD_ORIENT.LANDSCAPE if sf.en > sf.boy else WD_ORIENT.PORTRAIT
        b.page_width, b.page_height = Pt(sf.en), Pt(sf.boy)
        sol = max(0, min(54, int(min(s.x0 for s in ss)) - 2)) if ss else 36
        sag = max(0, min(36, int(sf.en - max(s.x1 for s in ss)) - 2)) if ss else 36
        b.left_margin, b.right_margin, b.top_margin, b.bottom_margin = Pt(sol), Pt(sag), 0, 0
        b.header_distance = b.footer_distance = 0
        # Aynı taban çizgisindeki parçalar tek paragrafta sekmeyle ayrılır.
        sat = []
        for s in ss:
            if sat and s.taban - sat[-1][0].taban < 0.6 * min(s.punto, sat[-1][0].punto):
                sat[-1].append(s)
            else:
                sat.append([s])
        imlec, en_cok, yerlesti = 0.0, sf.boy - 4, zemin is None

        def zemin_koy(par):
            r = par.add_run()
            ic = r.add_picture(_png_jpg(zemin), width=Pt(sf.en), height=Pt(sf.boy))._inline
            cizim = ic.getparent()
            cx, cy = int(Pt(sf.en)), int(Pt(sf.boy))
            capa = parse_xml(
                f'<wp:anchor {nsdecls("wp", "a", "r")} distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="1" behindDoc="1" '
                f'locked="1" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/>'
                f'<wp:positionH relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionH>'
                f'<wp:positionV relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionV>'
                f'<wp:extent cx="{cx}" cy="{cy}"/><wp:wrapNone/></wp:anchor>')
            for e in list(ic):
                if e.tag.endswith(("}docPr", "}cNvGraphicFramePr", "}graphic")):
                    capa.append(e)
            cizim.replace(ic, capa)

        def aralik(par, once, H):
            f = par.paragraph_format
            f.space_before, f.space_after, f.line_spacing_rule, f.line_spacing = Pt(once), 0, WD_LINE_SPACING.EXACTLY, Pt(H)
            f.widow_control = False

        ilk_ust = sat[0][0].taban - sat[0][0].punto * 0.96 if sat else 0
        if not sat or ilk_ust >= 2:
            par = doc.add_paragraph()
            H = max(1, min(ilk_ust, en_cok - 2)) if sat else 1
            aralik(par, 0, H)
            if not yerlesti:
                zemin_koy(par)
                yerlesti = True
            imlec = H
        for j, g in enumerate(sat):
            punto = max(s.punto for s in g)
            H = punto * 1.2
            if j + 1 < len(sat):
                H = max(2, min(H, sat[j + 1][0].taban - g[0].taban))
            once = max(0.0, g[0].taban - H * 0.8 - imlec)
            if imlec + once + H > en_cok:
                once = max(0.0, en_cok - imlec - H)
                H = min(H, max(2, en_cok - imlec - once))
            par = doc.add_paragraph()
            aralik(par, once, H)
            if not yerlesti:
                zemin_koy(par)
                yerlesti = True
            g = sorted(g, key=lambda s: s.x0)
            par.paragraph_format.left_indent = Pt(max(0, g[0].x0 - sol))
            par.paragraph_format.right_indent = Pt(-sag)
            for k, s in enumerate(g):
                if k:
                    par.paragraph_format.tab_stops.add_tab_stop(Pt(max(1, s.x0 - sol)), WD_TAB_ALIGNMENT.LEFT)
                    par.add_run("\t")
                for a, bc in s.parcalar():
                    _run(par, a, bc, acik_atla=False)
            imlec += once + H
        sf.s.close()
    doc.save(hedef)
    _ = Emu
    return bos, "Sayfa düzeni korundu: çizgi, şekil ve resimler arkada, yazılar düzenlenebilir"


def _pptx(pdf, secim, hedef, dpi):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
    from pptx.oxml.ns import qn
    from pptx.util import Pt

    d, su, bos = pdfium(pdf), Presentation(), []
    en, boy = d[secim[0]].get_size()
    ol0 = max(1, 72 / min(en, boy))          # PowerPoint en az 1 inç ister
    su.slide_width, su.slide_height = Pt(en * ol0), Pt(boy * ol0)
    for i in secim:
        sf = Sayfa(d, i)
        zemin, ss = _katman(sf, dpi)
        if not ss:
            bos.append(i)
        s = su.slides.add_slide(su.slide_layouts[6])
        o = min(en / sf.en, boy / sf.boy) * ol0
        dx, dy = (en * ol0 - sf.en * o) / 2, (boy * ol0 - sf.boy * o) / 2
        if zemin is not None:
            s.shapes.add_picture(_png_jpg(zemin), Pt(dx), Pt(dy), Pt(sf.en * o), Pt(sf.boy * o)).name = "Zemin"
        # Alt alta gelen, aynı hizadaki satırlar tek kutuda toplanır.
        kutular: list[list[Satir]] = []
        for x in ss:
            for k in reversed(kutular[-8:]):
                so = k[-1]
                ara = x.taban - so.taban
                hiza = abs(x.x0 - so.x0) < 2 or abs((x.x0 + x.x1) - (so.x0 + so.x1)) < 4
                duzgun = len(k) < 2 or abs(ara - (so.taban - k[-2].taban)) < 1.5
                if abs(x.punto - so.punto) < 0.6 and 0.8 * x.punto < ara < 1.7 * x.punto and hiza and duzgun:
                    k.append(x)
                    break
            else:
                kutular.append([x])
        for k in kutular:
            x0, x1, p = min(a.x0 for a in k), max(a.x1 for a in k), k[0].punto
            ust = k[0].taban - p * 0.93
            ara = (k[-1].taban - k[0].taban) / (len(k) - 1) if len(k) > 1 else p * 1.2
            t = s.shapes.add_textbox(Pt(dx + x0 * o), Pt(dy + ust * o), Pt((x1 - x0) * o + 4), Pt((ara * (len(k) - 1) + p * 1.2) * o))
            f = t.text_frame
            f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
            f.word_wrap, f.auto_size, f.vertical_anchor = False, MSO_AUTO_SIZE.NONE, MSO_ANCHOR.TOP
            orta = len(k) > 1 and any(abs(a.x0 - k[0].x0) > 3 for a in k)
            for j, a in enumerate(k):
                par = f.paragraphs[0] if j == 0 else f.add_paragraph()
                if orta:
                    from pptx.enum.text import PP_ALIGN
                    par.alignment = PP_ALIGN.CENTER
                if len(k) > 1 and j:
                    par.line_spacing = Pt(ara * o)
                for m, (font, punto, kalin, italik, renk, simge) in a.parcalar():
                    r = par.add_run()
                    r.text = XML_KOTU.sub("", m)
                    r.font.name, r.font.size = font, Pt(max(1, round(punto * o / (0.66 if simge else 1) * 2) / 2))
                    r.font.bold, r.font.italic = kalin, italik
                    r.font.color.rgb = RGBColor.from_string(renk)
                    if simge:
                        r._r.get_or_add_rPr().set("baseline", "30000" if simge > 0 else "-25000")
        sf.s.close()
    _ = qn
    su.save(hedef)
    return bos, "Yazılar düzenlenebilir kutularda; çizim ve resimler zemin görselinde"


def _metin(pdf, secim, hedef):
    akis, *_, bos, at = _akis(pdf, secim, sekil=False)
    out = []
    for tur, v in akis:
        if tur == "s":
            out.append(f"\n--- Sayfa {v + 1} ---\n")
        elif tur == "p":
            out.append(v.metin() + "\n")
        elif tur == "t":
            (kutu, xs, satir, hucre), hs = v
            tablo = [[""] * (len(xs) - 1) for _ in range(satir)]
            for r, k, _, _, kt in hucre:
                tablo[r][k] = " ".join(s.metin() for s in satirlar([h for h in hs if _icinde(h, kt)], 50))
            out += ["\t".join(r) for r in tablo] + [""]
    if len(bos) == len(secim):
        return bos, ""
    with open(hedef, "x", encoding="utf-8-sig", newline="\r\n") as f:
        f.write("\n".join(out).strip() + "\n")
    return bos, "Tablolar sekmeyle ayrıldı" if any(t == "t" for t, _ in akis) else ""


def pdf_donustur(dosya: str, hedef: str = "word", kip: str = "akan", sayfalar: str = "", dpi: int = 0, dosya_adi: str = "", parola: str = "") -> str:
    """PDF'i Word, PowerPoint, metin veya görsele çevirir."""
    p = pdf_ac(dosya, parola, "cikar")
    secim = sayfa_sec(sayfalar, len(p.pages))
    if hedef in ("png", "jpg"):
        dpi = max(36, min(600, int(dpi or 150)))
        d, tek = pdfium(p), len(secim) == 1
        k = None if tek else yeni_klasor(ad_sec(dosya_adi, dosya, "sayfalar"))
        for sira, i in enumerate(secim):
            sf = Sayfa(d, i)
            if sf.en * sf.boy * (dpi / 72) ** 2 > 120e6:
                raise ValueError(f"{i + 1}. sayfa bu çözünürlükte çok büyük; dpi değerini düşürün.")
            y = cikti_yolu(ad_sec(dosya_adi, dosya, f"s{i + 1}"), hedef) if tek else k / f"sayfa-{i + 1:0{len(str(len(p.pages)))}d}.{hedef}"
            sf.goruntu(dpi).save(y, **({"quality": 90} if hedef == "jpg" else {}), dpi=(dpi, dpi))
            sf.s.close()
            if sira % 25 == 24:
                print(f"{sira + 1}/{len(secim)} sayfa")
        return f"{len(secim)} görsel kaydedildi ({dpi} DPI): {y if tek else k}"
    dpi = max(72, min(300, int(dpi or 150)))
    uz = {"word": "docx", "powerpoint": "pptx", "metin": "txt"}.get(hedef)
    if not uz:
        raise ValueError("hedef: word, powerpoint, metin, png veya jpg olmalı.")
    yol = cikti_yolu(ad_sec(dosya_adi, dosya, hedef if hedef != "word" else "word"), uz)
    if hedef == "word":
        bos, bilgi = _word_duzen(p, secim, yol, dpi) if kip == "duzen" else _word_akis(p, secim, yol)
    elif hedef == "powerpoint":
        bos, bilgi = _pptx(p, secim, yol, dpi)
    else:
        bos, bilgi = _metin(p, secim, yol)
    if len(bos) == len(secim) and hedef == "metin":
        return "Bu sayfalarda metin yok, taranmış görüntü olabilir. Metin için kitap-tara skill'indeki OCR gerekir."
    out = [f"Kaydedildi: {yol} ({len(secim)} sayfa)"] + ([bilgi + "."] if bilgi else [])
    if bos:
        out.append(f"Düzenlenebilir yatay yazı bulunmayan sayfalar: {kisa(bos)}. Taranmış sayfa için OCR, yan duran sayfa için önce pdf_sayfa_duzenle (dondur) gerekir.")
    return "\n".join(out)


_ = MM
