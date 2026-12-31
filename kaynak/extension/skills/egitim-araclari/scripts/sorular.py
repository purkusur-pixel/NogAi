"""Tek soru listesinden kâğıt, web sayfası ve öteki uygulamaların içe aktarma dosyalarını üretir."""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import zipfile
from pathlib import Path

from evren_sdk import cikti_yolu
from ortak import dosya_adi, gercek, gomulu, sorulari_al

SABLON = Path(__file__).resolve().parent.parent / "sablon"
HARF = "ABCDEFGHIJ"
KAHOOT_SURE = (5, 10, 20, 30, 60, 120)


def _secmeli(s) -> bool:
    return bool(s.get("secenekler") and s["dogru"])


def _ayir(sorular, uygun, neden):
    """Uygun soruları ve dışarıda kalanların açıklamasını döndürür; hiçbir soru sessizce atlanmaz."""
    al, dis = [], {}
    for i, s in enumerate(gercek(sorular), 1):
        n = uygun(s)
        if n is True:
            al.append(s)
        else:
            dis.setdefault(n, []).append(str(i))
    return al, [f"{neden}: " + "; ".join(f"{', '.join(v)}. sorular ({n})" if len(v) > 1 else f"{v[0]}. soru ({n})" for n, v in dis.items())] if dis else []


def _cevap(s) -> str:
    if s.get("secenekler"):
        return ", ".join(HARF[i] for i in s["dogru"])
    return " / ".join(s.get("dogru") or [])


# ---------------------------------------------------------------- kâğıt
def _word(b, a, sorular, ad, anahtar):
    from docx import Document
    from docx.enum.text import WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt

    d = Document()
    for k in d.sections:
        k.page_width, k.page_height, k.left_margin, k.right_margin, k.top_margin, k.bottom_margin = Cm(21), Cm(29.7), Cm(2), Cm(2), Cm(1.8), Cm(1.8)
    n = d.styles["Normal"]
    n.font.name, n.font.size = "Calibri", Pt(11)
    n.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    n.paragraph_format.space_after = Pt(3)
    for st in ("Title", "Heading 1", "Heading 2"):
        r = d.styles[st].element.rPr.rFonts
        for k in list(r.attrib):
            del r.attrib[k]
        for k in ("ascii", "hAnsi", "cs"):
            r.set(qn("w:" + k), "Calibri")
    d.styles["Title"].font.size = Pt(20)
    d.add_heading(b, 0)
    if a:
        d.add_paragraph(a)
    d.add_paragraph("Ad Soyad: ______________________________     Sınıf: __________     Tarih: ____________").paragraph_format.space_after = Pt(10)

    def cizgi():
        p = d.add_paragraph()
        p.paragraph_format.space_after = Pt(12)
        e = OxmlElement("w:pBdr")
        for kenar in ("bottom", "between"):          # art arda gelen çizgili paragrafları Word tek kutu sayar
            c = OxmlElement("w:" + kenar)
            for k, v in (("val", "single"), ("sz", "4"), ("space", "1"), ("color", "999999")):
                c.set(qn("w:" + k), v)
            e.append(c)
        p._p.get_or_add_pPr().append(e)
        return p

    no = 0
    for s in sorular:
        if s["tur"] in ("bolum", "aciklama"):
            d.add_heading(s["soru"], 1 if s["tur"] == "bolum" else 2)
            if s["aciklama"]:
                d.add_paragraph(s["aciklama"])
            continue
        no += 1
        p = d.add_paragraph()
        p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(9), True
        p.add_run(f"{no}. {s['soru']}").bold = True
        if s["puan"]:
            p.add_run(f"  ({s['puan']} puan)")
        if s["yardim"]:
            y = d.add_paragraph()
            y.paragraph_format.keep_with_next = True
            y.add_run(s["yardim"]).italic = True
        if s.get("secenekler"):
            sec = s["secenekler"] + (["Diğer: ____________________"] if s["diger"] else [])
            for i, t in enumerate(sec):
                q = d.add_paragraph(("☐ " if s["tur"] == "onay_kutusu" else "") + f"{HARF[i] if i < 10 else i + 1}) {t}")
                q.paragraph_format.left_indent, q.paragraph_format.keep_with_next = Cm(0.8), i < len(sec) - 1
        elif s["tur"] in ("olcek", "yildiz"):
            q = d.add_paragraph("  ".join(x for x in (s.get("alt_etiket"), "     ".join(f"○ {i}" for i in range(s.get("alt", 1), s["ust"] + 1)), s.get("ust_etiket")) if x))
            q.paragraph_format.left_indent = Cm(0.8)
        elif s["tur"] in ("izgara", "onay_izgara"):
            t = d.add_table(rows=1 + len(s["satirlar"]), cols=1 + len(s["sutunlar"]), style="Table Grid")
            for i, x in enumerate(s["sutunlar"], 1):
                t.cell(0, i).text = x
            for i, x in enumerate(s["satirlar"], 1):
                t.cell(i, 0).text = x
                for j in range(1, len(s["sutunlar"]) + 1):
                    t.cell(i, j).text = "☐" if s["tur"] == "onay_izgara" else "○"
        else:
            for _ in range(4 if s["tur"] == "paragraf" else 1):
                cizgi()
    if anahtar and any(s.get("dogru") for s in sorular):
        d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        d.add_heading("Cevap anahtarı", 1)
        for i, s in enumerate(gercek(sorular), 1):
            if not s.get("dogru"):
                continue
            p = d.add_paragraph()
            p.add_run(f"{i}. {_cevap(s)}").bold = True
            if s["aciklama"]:
                p.add_run(f"  {s['aciklama']}")
    y = cikti_yolu(ad, "docx")
    d.save(str(y))
    return y, []


def _yazi_tipi():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    win, dj = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts", Path("/usr/share/fonts/truetype/dejavu")
    mac = Path("/System/Library/Fonts/Supplemental")
    for d, b in ((win / "segoeui.ttf", win / "segoeuib.ttf"), (win / "arial.ttf", win / "arialbd.ttf"), (dj / "DejaVuSans.ttf", dj / "DejaVuSans-Bold.ttf"), (mac / "Arial.ttf", mac / "Arial Bold.ttf")):
        if d.exists() and b.exists():
            pdfmetrics.registerFont(TTFont("Evr", str(d)))
            pdfmetrics.registerFont(TTFont("EvrB", str(b)))
            return
    raise RuntimeError("Türkçe harf içeren yazı tipi bulunamadı.")


def _pdf(b, a, sorular, ad, anahtar):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import CondPageBreak, HRFlowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    _yazi_tipi()
    e = lambda t: html.escape(t).replace("\n", "<br/>")
    S = lambda n, **k: ParagraphStyle(n, **{**dict(fontName="Evr", fontSize=10.5, leading=15), **k})
    g, soru, sec, h1, h2, kc = S("g"), S("s", fontName="EvrB", spaceBefore=9, spaceAfter=3), S("c", leftIndent=16), S("h", fontName="EvrB", fontSize=15, leading=20, spaceBefore=14, spaceAfter=4), S("h2", fontName="EvrB", fontSize=12, leading=16, spaceBefore=10, spaceAfter=3), S("k", fontSize=9, leading=12)
    # Yuvarlak ve kare, yazı tipinde bulunmayabilir; çizim olarak konur.
    from reportlab.graphics.shapes import Circle, Drawing, Rect

    def isaret(kare):
        c = Drawing(10, 10)
        c.add(Rect(1, 1, 8, 8, fillColor=None, strokeColor=colors.black, strokeWidth=.8) if kare else Circle(5, 5, 4, fillColor=None, strokeColor=colors.black, strokeWidth=.8))
        return c
    cizgi = lambda: HRFlowable(width="100%", thickness=.6, color=colors.HexColor("#999999"), spaceBefore=17, spaceAfter=0)
    h = [Paragraph(e(b), S("t", fontName="EvrB", fontSize=19, leading=24, spaceAfter=6))]
    if a:
        h.append(Paragraph(e(a), g))
    h += [Spacer(1, 8), Paragraph("Ad Soyad: ______________________________ &nbsp;&nbsp; Sınıf: __________ &nbsp;&nbsp; Tarih: ____________", g), Spacer(1, 6)]
    no = 0
    for s in sorular:
        if s["tur"] in ("bolum", "aciklama"):
            h += [CondPageBreak(4 * cm), Paragraph(e(s["soru"]), h1 if s["tur"] == "bolum" else h2)] + ([Paragraph(e(s["aciklama"]), g)] if s["aciklama"] else [])
            continue
        no += 1
        bl = [Paragraph(f"{no}. {e(s['soru'])}" + (f' <font name="Evr">({s["puan"]} puan)</font>' if s["puan"] else ""), soru)]
        if s["yardim"]:
            bl.append(Paragraph(e(s["yardim"]), kc))
        if s.get("secenekler"):
            for i, t in enumerate(s["secenekler"] + (["Diğer: ____________________"] if s["diger"] else [])):
                p = Paragraph(f"{HARF[i] if i < 10 else i + 1}) {e(t)}", sec if s["tur"] != "onay_kutusu" else g)
                bl.append(Table([[isaret(True), p]], colWidths=[1 * cm, 16 * cm], style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (0, 0), "RIGHT"), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]) if s["tur"] == "onay_kutusu" else p)
        elif s["tur"] in ("olcek", "yildiz"):
            hc = [Paragraph(e(s.get("alt_etiket", "")), kc)] + [[isaret(False), Paragraph(str(i), kc)] for i in range(s.get("alt", 1), s["ust"] + 1)] + [Paragraph(e(s.get("ust_etiket", "")), kc)]
            bl.append(Table([hc], colWidths=[3.2 * cm] + [min(1.2, 10.4 / (len(hc) - 2)) * cm] * (len(hc) - 2) + [3.2 * cm], hAlign="LEFT", style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
        elif s["tur"] in ("izgara", "onay_izgara"):
            k = len(s["sutunlar"])
            bl.append(Table([[""] + [Paragraph(e(x), kc) for x in s["sutunlar"]]] + [[Paragraph(e(x), kc)] + [isaret(s["tur"] == "onay_izgara") for _ in range(k)] for x in s["satirlar"]],
                            colWidths=[5 * cm] + [12 * cm / k] * k, style=TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 1), (-1, -1), "CENTER")])))
        else:
            bl += [cizgi() for _ in range(4 if s["tur"] == "paragraf" else 1)]
        h.append(KeepTogether(bl))
    if anahtar and any(s.get("dogru") for s in sorular):
        h += [PageBreak(), Paragraph("Cevap anahtarı", h1)] + [Paragraph(f'<font name="EvrB">{i}. {e(_cevap(s))}</font> &nbsp; {e(s["aciklama"])}', g) for i, s in enumerate(gercek(sorular), 1) if s.get("dogru")]
    y = cikti_yolu(ad, "pdf")

    def alt(c, _):
        c.setFont("Evr", 8.5)
        c.drawRightString(A4[0] - 2 * cm, 1.1 * cm, str(c.getPageNumber()))
    SimpleDocTemplate(str(y), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.9 * cm, title=b).build(h, onFirstPage=alt, onLaterPages=alt)
    return y, []


# ---------------------------------------------------------------- web
def _web(b, a, sorular, ad, _):
    al, uyari = _ayir(sorular, lambda s: True if _secmeli(s) or (s["tur"] == "kisa" and s["dogru"]) else "doğru yanıtı yok", "Web testine girmeyenler")
    if not al:
        raise ValueError("Doğru yanıtı yazılmış soru yok.")
    v = {"baslik": b, "aciklama": a, "sorular": [{"s": s["soru"], "o": s.get("secenekler"), "d": s["dogru"], "a": s["aciklama"], "c": s["tur"] == "onay_kutusu"} for s in al]}
    y = cikti_yolu(ad + "-web", "html")
    y.write_text((SABLON / "test.html").read_text(encoding="utf-8").replace("__BASLIK__", html.escape(b)).replace("__VERI__", gomulu(v)), encoding="utf-8")
    return y, uyari + ["Web testinde doğru yanıtlar sayfanın kaynağında görünür ve sonuç hiçbir yere gönderilmez; alıştırma içindir, not vermek için Google Forms kullanın."]


# ---------------------------------------------------------------- uygulamalar
def _kahoot(b, a, sorular, ad, _):
    from openpyxl import Workbook

    def uygun(s):
        if not _secmeli(s):
            return "seçmeli değil veya doğru yanıtı yok"
        if len(s["secenekler"]) > 4:
            return "4'ten çok seçenek"
        if len(s["soru"]) > 120:
            return f"soru {len(s['soru'])} karakter, sınır 120"
        if any(len(x) > 75 for x in s["secenekler"]):
            return "75 karakteri aşan seçenek"
        return True
    al, uyari = _ayir(sorular, uygun, "Kahoot dosyasına girmeyenler")
    if not al:
        raise ValueError("Kahoot'a uygun soru yok. " + " ".join(uyari))
    w = Workbook()
    t = w.active
    t["B2"], t["B3"] = "Quiz template", b
    t["B4"] = "Add questions, at least two answer alternatives, time limit and choose correct answers (at least one)."
    for i, x in enumerate(["Question - max 120 characters", *(f"Answer {k} - max 75 characters" for k in range(1, 5)), "Time limit (sec) - 5, 10, 20, 30, 60, 90, 120, or 240 secs", "Correct answer(s) - choose at least one"], 2):
        t.cell(8, i, x)
        t.column_dimensions[t.cell(8, i).column_letter].width = 44 if i == 2 else 24
    for r, s in enumerate(al, 9):
        sure = next((k for k in KAHOOT_SURE if k >= (s["sure"] or 20)), 120)
        for c, x in enumerate([r - 8, s["soru"], *(s["secenekler"] + [""] * 4)[:4], sure, ",".join(str(i + 1) for i in s["dogru"])], 1):
            if x != "":
                h = t.cell(r, c, x)
                if isinstance(x, str):
                    h.data_type = "s"          # "=" ile başlayan metin formül sayılmasın
    y = cikti_yolu(ad + "-kahoot", "xlsx")
    w.save(str(y))
    return y, uyari


def _wayground(b, a, sorular, ad, _):
    from openpyxl import Workbook

    def uygun(s):
        if s["tur"] == "paragraf" or (s["tur"] == "kisa" and s["dogru"]):
            return True
        return True if _secmeli(s) and len(s["secenekler"]) <= 5 else "5'ten çok seçenek" if _secmeli(s) else "tür desteklenmiyor veya doğru yanıtı yok"
    al, uyari = _ayir(sorular, uygun, "Wayground dosyasına girmeyenler")
    if not al:
        raise ValueError("Wayground'a uygun soru yok. " + " ".join(uyari))
    w = Workbook()
    t = w.active
    t.append(["Question Text", "Question Type", *(f"Option {i}" for i in range(1, 6)), "Correct Answer", "Time in seconds", "Image Link", "Answer explanation"])
    for s in al:
        if s.get("secenekler"):
            tur, sec, d = ("Checkbox" if s["tur"] == "onay_kutusu" else "Multiple Choice"), s["secenekler"], ",".join(str(i + 1) for i in s["dogru"])
        elif s["tur"] == "kisa":
            # Boşluk doldurmada kabul edilen yanıtlar seçenek sütunlarına, ilki doğru yanıta yazılır.
            tur, sec, d = "Fill-in-the-Blank", s["dogru"][:5], s["dogru"][0]
        else:
            tur, sec, d = "Open-Ended", [], ""
        t.append([s["soru"], tur, *(sec + [""] * 5)[:5], d, s["sure"] or 30, "", s["aciklama"]])
        for h in t[t.max_row]:
            if isinstance(h.value, str):
                h.data_type = "s"
    y = cikti_yolu(ad + "-wayground", "xlsx")
    w.save(str(y))
    return y, uyari


def _anki(b, a, sorular, ad, _):
    al, uyari = _ayir(sorular, lambda s: True if s.get("dogru") else "yanıtı yok", "Anki dosyasına girmeyenler")
    if not al:
        raise ValueError("Yanıtı yazılmış soru yok.")
    k = lambda t: html.escape(t, quote=False).replace("\n", "<br>").replace("\t", " ")
    o = ["#separator:tab", "#html:true", "#columns:Ön\tArka", "#tags:" + dosya_adi(b)]
    for s in al:
        on, ark = k(s["soru"]), k(_cevap(s))
        if s.get("secenekler"):
            on += "<br><br>" + "<br>".join(f"{HARF[i]}) {k(x)}" for i, x in enumerate(s["secenekler"][:10]))
            ark = "<br>".join(f"{HARF[i]}) {k(s['secenekler'][i])}" for i in s["dogru"])
        # '#' ile başlayan satır yorum sayılır, tırnak alanı böler: alanlar tırnağa alınır.
        o.append("\t".join('"' + x.replace('"', '""') + '"' for x in (on, ark + (f"<br><br>{k(s['aciklama'])}" if s["aciklama"] else ""))))
    y = cikti_yolu(ad + "-anki", "txt")
    y.write_text("\n".join(o) + "\n", encoding="utf-8")
    return y, uyari


def _moodle(b, a, sorular, ad, _):
    al, uyari = _ayir(sorular, lambda s: True if s["tur"] == "paragraf" or s.get("dogru") else "doğru yanıtı yok", "Moodle dosyasına girmeyenler")
    if not al:
        raise ValueError("Moodle'a uygun soru yok.")
    k = lambda t: re.sub(r"([~=#{}:\\])", r"\\\1", t).replace("\n", "\\n")
    o = [f"// {' '.join(b.split())}", f"$CATEGORY: {' '.join(b.split()).replace('/', '//')}", ""]
    for i, s in enumerate(al, 1):
        g = f"\n####{k(s['aciklama'])}" if s["aciklama"] else ""
        if s["tur"] == "paragraf":
            c = ""
            g = ""
        elif s["tur"] == "kisa":
            c = "\n" + "\n".join(f"={k(x)}" for x in s["dogru"]) + g + "\n"
        elif s["tur"] == "dogru_yanlis":
            c = ("TRUE" if s["dogru"] == [0] else "FALSE") + g
        elif s["tur"] == "onay_kutusu":
            p, q = len(s["dogru"]), len(s["secenekler"]) - len(s["dogru"])
            yuz = lambda n: f"{100 / n:.5f}".rstrip("0").rstrip(".")
            c = "\n" + "\n".join(f"~%{yuz(p) if j in s['dogru'] else '-' + yuz(q)}%{k(x)}" for j, x in enumerate(s["secenekler"])) + g + "\n"
        else:
            c = "\n" + "\n".join(("=" if j in s["dogru"] else "~") + k(x) for j, x in enumerate(s["secenekler"])) + g + "\n"
        o.append(f"::S{i:02d}:: [plain]{k(s['soru'])} {{{c}}}\n")
    y = cikti_yolu(ad + "-moodle-gift", "txt")
    y.write_text("\n".join(o), encoding="utf-8")
    return y, uyari


def _h5p(b, a, sorular, ad, _):
    al, uyari = _ayir(sorular, lambda s: True if s["tur"] in ("coktan_secmeli", "acilir", "dogru_yanlis") and s["dogru"] else "tek doğrulu seçmeli değil", "H5P metnine girmeyenler")
    if not al:
        raise ValueError("H5P'ye uygun soru yok.")
    o = []
    for s in al:
        i = s["dogru"][0]
        o.append("\n".join([" ".join(s["soru"].split()), s["secenekler"][i], *(x for j, x in enumerate(s["secenekler"]) if j != i)]))
    y = cikti_yolu(ad + "-h5p-metin", "txt")
    y.write_text("\n\n".join(o) + "\n", encoding="utf-8")
    return y, uyari


def _scratch(b, a, sorular, ad, _):
    al, uyari = _ayir(sorular, lambda s: True if (_secmeli(s) and s["tur"] != "onay_kutusu") or (s["tur"] == "kisa" and s["dogru"]) else "tek yanıtlı değil", "Scratch oyununa girmeyenler")
    if not al:
        raise ValueError("Scratch oyununa uygun soru yok.")
    sor = [s["soru"] + ("  " + "  ".join(f"{HARF[i]}) {x}" for i, x in enumerate(s["secenekler"])) if s.get("secenekler") else "") for s in al]
    cev = [HARF[s["dogru"][0]] if s.get("secenekler") else s["dogru"][0] for s in al]
    sahne = '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360"><rect width="480" height="360" fill="#dceaff"/><circle cx="410" cy="62" r="30" fill="#ffd34d"/><path d="M0 270Q120 215 240 262T480 250V360H0z" fill="#8fcf87"/></svg>'
    kukla = '<svg xmlns="http://www.w3.org/2000/svg" width="110" height="130"><ellipse cx="55" cy="70" rx="42" ry="50" fill="#7a5bd0"/><circle cx="38" cy="54" r="17" fill="#fff"/><circle cx="72" cy="54" r="17" fill="#fff"/><circle cx="40" cy="56" r="7" fill="#1d1d33"/><circle cx="70" cy="56" r="7" fill="#1d1d33"/><path d="M48 70h14l-7 12z" fill="#ffb02e"/><path d="M18 26l8-20 16 14zM92 26L84 6 68 20z" fill="#5f43b2"/></svg>'
    B: dict = {}

    def blok(op, girdi=None, alan=None, ust=None, bas=False, golge=False):
        i = f"b{len(B)}"
        B[i] = {"opcode": op, "next": None, "parent": ust, "inputs": girdi or {}, "fields": alan or {}, "shadow": golge, "topLevel": bas, **({"x": 60, "y": 60} if bas else {})}
        return i

    def zincir(ust, *ids):
        for o, y in zip(ids, ids[1:]):
            B[o]["next"], B[y]["parent"] = y, o
        B[ids[0]]["parent"] = ust
        return ids[0]
    yaz, sayi = (lambda t: [1, [10, str(t)]]), (lambda t: [1, [4, str(t)]])
    LS, LC, PU, SI = ["Sorular", "liste_s"], ["Yanıtlar", "liste_c"], ["Puan", "deg_p"], ["Sıra", "deg_s"]
    puan, sira = [12, *PU], [12, *SI]

    def ic(op, girdi, alan=None):
        i = blok(op, girdi, alan)
        for v in girdi.values():
            if isinstance(v[1], str):
                B[v[1]]["parent"] = i
        return i
    oge = lambda l: ic("data_itemoflist", {"INDEX": [3, sira, [7, "1"]]}, {"LIST": l})
    yanit = lambda: ic("sensing_answer", {})
    rap = lambda i: [3, i, [10, ""]]
    bas = blok("event_whenflagclicked", bas=True)
    p0 = blok("data_setvariableto", {"VALUE": yaz(0)}, {"VARIABLE": PU})
    s0 = blok("data_setvariableto", {"VALUE": yaz(1)}, {"VARIABLE": SI})
    selam = ic("looks_sayforsecs", {"MESSAGE": yaz(f"{b}! {len(al)} soru var. Seçmeli soruda harfi yaz."), "SECS": sayi(3)})
    uz = ic("data_lengthoflist", {}, {"LIST": LS})
    ask = ic("sensing_askandwait", {"QUESTION": rap(oge(LS))})
    esit = ic("operator_equals", {"OPERAND1": rap(yanit()), "OPERAND2": rap(oge(LC))})
    art = blok("data_changevariableby", {"VALUE": sayi(1)}, {"VARIABLE": PU})
    dogru = ic("looks_sayforsecs", {"MESSAGE": yaz("Doğru!"), "SECS": sayi(1)})
    ziplat = [blok("motion_changeyby", {"DY": sayi(v)}) for v in (25, -25)]
    yan = ic("looks_sayforsecs", {"MESSAGE": rap(ic("operator_join", {"STRING1": yaz("Doğru yanıt: "), "STRING2": rap(oge(LC))})), "SECS": sayi(3)})
    eger = ic("control_if_else", {"CONDITION": [2, esit], "SUBSTACK": [2, zincir(None, art, ziplat[0], dogru, ziplat[1])], "SUBSTACK2": [2, yan]})
    ilerle = blok("data_changevariableby", {"VALUE": sayi(1)}, {"VARIABLE": SI})
    don = ic("control_repeat", {"TIMES": [3, uz, [6, "10"]], "SUBSTACK": [2, zincir(None, ask, eger, ilerle)]})
    son = ic("looks_say", {"MESSAGE": rap(ic("operator_join", {"STRING1": yaz("Bitti! Puanın: "), "STRING2": [3, puan, [10, ""]]}))})
    zincir(None, bas, p0, s0, selam, don, son)
    var = {}

    def kostum(n, svg, x, y):
        v = svg.encode()
        m = hashlib.md5(v).hexdigest()
        var[m + ".svg"] = v
        return {"name": n, "assetId": m, "md5ext": m + ".svg", "dataFormat": "svg", "rotationCenterX": x, "rotationCenterY": y, "bitmapResolution": 1}
    ortak = {"broadcasts": {}, "comments": {}, "currentCostume": 0, "sounds": [], "volume": 100}
    mon = {"id": "deg_p", "mode": "default", "opcode": "data_variable", "params": {"VARIABLE": "Puan"}, "spriteName": None, "value": 0, "width": 0, "height": 0, "x": 8, "y": 8, "visible": True, "sliderMin": 0, "sliderMax": 100, "isDiscrete": True}
    pr = {"targets": [
        {"isStage": True, "name": "Stage", "variables": {"deg_p": ["Puan", 0], "deg_s": ["Sıra", 1]}, "lists": {"liste_s": ["Sorular", sor], "liste_c": ["Yanıtlar", cev]}, "blocks": {}, **ortak, "costumes": [kostum("sahne", sahne, 240, 180)], "layerOrder": 0, "tempo": 60, "videoTransparency": 50, "videoState": "on", "textToSpeechLanguage": None},
        {"isStage": False, "name": "Baykuş", "variables": {}, "lists": {}, "blocks": B, **ortak, "costumes": [kostum("baykus", kukla, 55, 65)], "layerOrder": 1, "visible": True, "x": -120, "y": -40, "size": 100, "direction": 90, "draggable": False, "rotationStyle": "all around"}],
        "monitors": [mon], "extensions": [], "meta": {"semver": "3.0.0", "vm": "0.2.0", "agent": "NogAi Studio"}}
    y = cikti_yolu(ad + "-scratch", "sb3")
    with zipfile.ZipFile(y, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json", json.dumps(pr, ensure_ascii=False))
        for n, v in var.items():
            z.writestr(n, v)
    if max(map(len, sor)) > 200:
        uyari.append("Scratch'te uzun sorular konuşma balonuna sığmayabilir; soruları kısaltın.")
    return y, uyari


BICIM = {
    "word": (_word, "Word'de veya LibreOffice'te açılır."),
    "pdf": (_pdf, "Yazdırmaya hazır."),
    "web": (_web, "Çift tıklayınca tarayıcıda açılır, internet istemez. Google Sites: Ekle > Yerleştir > Kod yerleştir, dosyanın içeriğini yapıştırın."),
    "kahoot": (_kahoot, "Kahoot'ta Create > Add question > Import > Import spreadsheet."),
    "wayground": (_wayground, "Wayground'da yeni test oluştururken içe aktar / Import from spreadsheet."),
    "anki": (_anki, "Anki'de Dosya > İçe Aktar. Not türü Temel (Basic), deste sizin seçtiğiniz."),
    "moodle": (_moodle, "Moodle'da Soru bankası > İçe aktar > GIFT biçimi."),
    "h5p": (_h5p, "H5P'de Single Choice Set içeriği oluşturun, sorular bölümünde Textual görünümüne yapıştırın. Doğru yanıt her soruda ilk seçenektir, H5P karıştırır."),
    "scratch": (_scratch, "scratch.mit.edu'da Oluştur, sonra Dosya > Bilgisayarından yükle. Yeşil bayrağa basınca oyun başlar."),
}


def soru_dosyalari(baslik: str, bicimler: list, sorular: list | None = None, sorular_dosyasi: str = "", aciklama: str = "", cevap_anahtari: bool = True) -> str:
    bicimler = [bicimler] if isinstance(bicimler, str) else list(bicimler or [])
    if kotu := [b for b in bicimler if b not in BICIM]:
        raise ValueError(f"Bilinmeyen biçim: {', '.join(map(str, kotu))}. Seçenekler: {', '.join(BICIM)}. Google Forms için google_form_betigi kullan.")
    if not bicimler:
        raise ValueError("En az bir biçim seçin: " + ", ".join(BICIM))
    s, ad, out, hata = sorulari_al(sorular, sorular_dosyasi), dosya_adi(baslik), [], 0
    for b in dict.fromkeys(bicimler):
        f, nasil = BICIM[b]
        try:
            y, uyari = f(baslik.strip(), aciklama, s, ad, cevap_anahtari)
            out.append(f"{b}: {y}\n  Nasıl kullanılır: {nasil}" + "".join(f"\n  UYARI: {u}" for u in uyari))
        except ValueError as e:
            hata += 1
            out.append(f"{b}: ÜRETİLMEDİ. {e}")
    if hata == len(set(bicimler)):
        raise ValueError("\n".join(out))
    return "\n".join(out)
