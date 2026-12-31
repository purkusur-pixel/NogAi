"""Word, Excel, PowerPoint ve görselden PDF."""
from __future__ import annotations

import io
import os
import re
import subprocess
import tempfile
from pathlib import Path

import pikepdf

from ortak import MM, arac_bul, cikti_yolu, girdi_yolu, yaz, yazi_tipi, baytlar

OFIS = {".docx": "word", ".doc": "word", ".rtf": "word", ".odt": "word", ".xlsx": "excel", ".xlsm": "excel", ".xls": "excel", ".ods": "excel",
        ".csv": "excel", ".pptx": "powerpoint", ".ppt": "powerpoint", ".odp": "powerpoint"}
GORSEL = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".svg"}

# Dosya yolları komuta yazılmaz, ortam değişkeniyle geçer. Makrolar kapalı açılır (AutomationSecurity 3).
_PS = {
    "word": r"""$a=New-Object -ComObject Word.Application;try{$a.Visible=$false;$a.DisplayAlerts=0;$a.AutomationSecurity=3
$d=$a.Documents.Open($env:EVREN_G,$false,$true,$false,'x');$d.ExportAsFixedFormat($env:EVREN_C,17);$d.Close($false)}finally{$a.Quit()}""",
    "excel": r"""$a=New-Object -ComObject Excel.Application;try{$a.Visible=$false;$a.DisplayAlerts=$false;$a.AutomationSecurity=3
$d=$a.Workbooks.Open($env:EVREN_G,0,$true,[Type]::Missing,'x')
if($env:EVREN_Y){foreach($s in $d.Worksheets){try{$s.PageSetup.Orientation=[int]$env:EVREN_Y}catch{}}}
$d.ExportAsFixedFormat(0,$env:EVREN_C);$d.Close($false)}finally{$a.Quit()}""",
    "powerpoint": r"""$a=New-Object -ComObject PowerPoint.Application;try{$a.AutomationSecurity=3
$d=$a.Presentations.Open($env:EVREN_G,-1,0,0);$d.SaveAs($env:EVREN_C,32);$d.Close()}finally{$a.Quit()}""",
}


def _office(yol: Path, tur: str, yon: str) -> bytes | None:
    """Kurulu Microsoft Office ile çevirir (yalnızca Windows)."""
    if os.name != "nt":
        return None
    ps = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    with tempfile.TemporaryDirectory() as g:
        c = Path(g) / "cikti.pdf"
        try:
            r = subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", "$ErrorActionPreference='Stop';" + _PS[tur]],
                               env={**os.environ, "EVREN_G": str(yol), "EVREN_C": str(c), "EVREN_Y": {"yatay": "2", "dikey": "1"}.get(yon, "")},
                               capture_output=True, timeout=240, creationflags=0x08000000)
        except subprocess.TimeoutExpired:
            print("Office yanıt vermedi, başka yöntem deneniyor.")
            return None
        if c.exists() and c.stat().st_size:
            return c.read_bytes()
        hata = r.stderr.decode("utf-8", "replace").strip()
        if "80040154" not in hata:      # sınıf kayıtlı değil: Office kurulu değil, sessizce geç
            print("Office ile çevrilemedi: " + hata[:200])
    return None


def _libre(yol: Path) -> bytes | None:
    p = [os.path.join(os.environ.get(k, ""), "LibreOffice", "program", "soffice.exe") for k in ("ProgramFiles", "ProgramFiles(x86)")] if os.name == "nt" else ["/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    prog = arac_bul("soffice", *p)
    if not prog:
        return None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as g:
        try:
            subprocess.run([prog, "-env:UserInstallation=" + (Path(g) / "profil").as_uri(), "--headless", "--norestore", "--convert-to", "pdf",
                            "--outdir", g, str(yol)], capture_output=True, timeout=240, **({"creationflags": 0x08000000} if os.name == "nt" else {}))
        except subprocess.TimeoutExpired:
            print("LibreOffice yanıt vermedi.")
            return None
        c = Path(g) / (yol.stem + ".pdf")
        return c.read_bytes() if c.exists() and c.stat().st_size else None


# ---------- Office olmadan ----------

def _kacis(m):
    return m.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _word_yalin(yol: Path) -> bytes:
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table as DT
    from docx.text.paragraph import Paragraph as DP
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    doc, yt = Document(str(yol)), yazi_tipi()
    b = doc.sections[0]
    en, boy = (b.page_width or 7560310).__int__() / 12700, (b.page_height or 10692130).__int__() / 12700
    ke = lambda v: max(20, (v if v is not None else 914400) / 12700)
    c = io.BytesIO()
    pdf = SimpleDocTemplate(c, pagesize=(en, boy), leftMargin=ke(b.left_margin), rightMargin=ke(b.right_margin),
                            topMargin=ke(b.top_margin), bottomMargin=ke(b.bottom_margin), title=doc.core_properties.title or yol.stem)
    varsayilan = doc.styles["Normal"].font.size
    varsayilan = varsayilan.pt if varsayilan else 11
    sayac = {}

    def boy_bul(st):
        while st is not None:
            if st.font.size:
                return st.font.size.pt
            st = st.base_style
        return varsayilan

    def par(p, genislik):
        out, ad = [], (p.style.name or "") if p.style else ""
        punto = boy_bul(p.style)
        bas = re.match(r"(?:Heading|Başlık) ?(\d)", ad)
        metin, kir = "", False
        for r in p.iter_inner_content():
            for q in (r.runs if hasattr(r, "runs") else [r]):
                for br in q._element.findall(qn("w:br")):
                    kir |= br.get(qn("w:type")) == "page"
                for bl in q._element.iter(qn("a:blip")):
                    kimlik = bl.get(qn("r:embed"))
                    if kimlik in p.part.related_parts:
                        try:
                            veri = p.part.related_parts[kimlik].blob
                            from PIL import Image as Pil
                            g, y = Pil.open(io.BytesIO(veri)).size
                            ex = next(q._element.iter(qn("wp:extent")), None)
                            G = int(ex.get("cx")) / 12700 if ex is not None else g * 0.75
                            G = min(G, genislik, (boy * 0.75) * g / y)
                            out.append(Image(io.BytesIO(veri), G, G * y / g, hAlign={1: "CENTER", 2: "RIGHT"}.get(int(p.alignment or 0), "LEFT")))
                        except Exception:  # noqa: BLE001 - EMF gibi türler
                            print("(bir görsel aktarılamadı)")
                t = _kacis(q.text).replace("\n", "<br/>").replace("\t", "&nbsp;&nbsp;&nbsp;&nbsp;")
                if not t:
                    continue
                f = q.font
                if f.color is not None and f.color.type is not None and f.color.rgb is not None:
                    t = f'<font color="#{f.color.rgb}">{t}</font>'
                if f.size:
                    t = f'<font size="{f.size.pt:g}">{t}</font>'
                for k, e in ((f.superscript, "super"), (f.subscript, "sub"), (q.underline, "u"), (q.italic, "i"), (q.bold, "b")):
                    if k:
                        t = f"<{e}>{t}</{e}>"
                metin += t
        en_buyuk = max([q.font.size.pt for q in p.runs if q.font.size] + [punto])
        k = dict(fontName=yt + ("-B" if bas or ad in ("Title", "Konu Başlığı") else ""), fontSize=punto, leading=en_buyuk * 1.3,
                 alignment={1: 1, 2: 2, 3: 4}.get(int(p.alignment) if p.alignment is not None else 0, 0), spaceAfter=6,
                 spaceBefore=10 if bas else 0, keepWithNext=1 if bas else 0)
        pf = p.paragraph_format
        if pf.left_indent:
            k["leftIndent"] = max(0, pf.left_indent.pt)
        if pf.first_line_indent:
            k["firstLineIndent"] = pf.first_line_indent.pt
        num = p._element.find(".//" + qn("w:numPr"))
        liste = num is not None or re.match(r"(List|Liste)", ad)
        if liste and metin:
            dz = 0
            if num is not None and num.find(qn("w:ilvl")) is not None:
                dz = int(num.find(qn("w:ilvl")).get(qn("w:val")))
            sirali = "Number" in ad or "Numara" in ad
            if num is not None and num.find(qn("w:numId")) is not None:
                sirali = _sirali_mi(doc, num.find(qn("w:numId")).get(qn("w:val")), dz)
            anahtar = (ad, dz)
            sayac[anahtar] = sayac.get(anahtar, 0) + 1
            im = f"{sayac[anahtar]}." if sirali else "•"
            k.update(leftIndent=18 * (dz + 1), firstLineIndent=0, bulletIndent=18 * dz + 4, bulletFontName=yt, bulletFontSize=punto, spaceAfter=3)
            metin = f"<bullet>{im}</bullet>{metin}"
        elif metin:
            sayac.clear()
        if metin.strip():
            out.append(Paragraph(metin, ParagraphStyle("p", **k)))
        elif not out:
            out.append(Spacer(1, punto * 0.8))
        if kir or pf.page_break_before:
            out.insert(0 if pf.page_break_before else len(out), PageBreak())
        return out

    def tablo(t, genislik):
        satirlar, birlesim, gor = [], [], {}
        for r, row in enumerate(t.rows):
            s = []
            for k, h in enumerate(row.cells):
                a = h._tc
                if a in gor:
                    gor[a][1] = (k, r)
                    s.append("")
                    continue
                gor[a] = [(k, r), (k, r)]
                ic = []
                for q in h.iter_inner_content():
                    ic += par(q, genislik / max(1, len(row.cells)) - 8) if isinstance(q, DP) else [Paragraph("[iç tablo]", ParagraphStyle("x", fontName=yt))]
                s.append(ic)
            satirlar.append(s)
        n = max(len(s) for s in satirlar)
        satirlar = [s + [""] * (n - len(s)) for s in satirlar]
        birlesim = [("SPAN", a, z) for a, z in gor.values() if a != z]
        w = [(c.width or 0) for c in t.columns]
        top = sum(w)
        gen = [genislik * x / top for x in w] if top and len(w) == n and min(w) > 0 else [genislik / n] * n
        return Table(satirlar, colWidths=gen, style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#8a93a3")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), *birlesim]), splitInRow=1)

    akis = []
    for o in doc.iter_inner_content():
        if isinstance(o, DT):
            if o.rows:
                akis += [tablo(o, pdf.width), Spacer(1, 8)]
        else:
            akis += par(o, pdf.width)
    pdf.build(akis or [Spacer(1, 1)])
    return c.getvalue()


def _sirali_mi(doc, numid, dz) -> bool:
    from docx.oxml.ns import qn
    try:
        kok = doc.part.numbering_part.element
        n = next(x for x in kok.findall(qn("w:num")) if x.get(qn("w:numId")) == numid)
        a = n.find(qn("w:abstractNumId")).get(qn("w:val"))
        ab = next(x for x in kok.findall(qn("w:abstractNum")) if x.get(qn("w:abstractNumId")) == a)
        lv = next(x for x in ab.findall(qn("w:lvl")) if x.get(qn("w:ilvl")) == str(dz))
        return lv.find(qn("w:numFmt")).get(qn("w:val")) != "bullet"
    except Exception:  # noqa: BLE001
        return False


def _hucre(v, bicim="General") -> str:
    import datetime as dt
    if v is None:
        return ""
    if isinstance(v, bool):
        return "DOĞRU" if v else "YANLIŞ"
    if isinstance(v, dt.datetime):
        return v.strftime("%d.%m.%Y" if not (v.hour or v.minute or v.second) else "%d.%m.%Y %H:%M")
    if isinstance(v, dt.date):
        return v.strftime("%d.%m.%Y")
    if isinstance(v, (int, float)):
        ond = re.search(r"\.(0+)", bicim or "")
        yuzde, k = "%" in (bicim or ""), len(ond[1]) if ond else 0
        if yuzde:
            v *= 100
        if ond or yuzde or re.search(r"#,##0|^0$", bicim or ""):
            m = f"{v:,.{k}f}" if "," in bicim else f"{v:.{k}f}"
        else:
            m = f"{v:.10g}" if isinstance(v, float) else str(v)
        m = m.replace(",", "\0").replace(".", ",").replace("\0", ".")
        return "%" + m if yuzde else m
    return str(v)


def _excel_oku(yol: Path):
    uz = yol.suffix.lower()
    if uz == ".csv":
        import csv
        ham = yol.read_bytes()
        for kod in ("utf-8-sig", "cp1254"):
            try:
                metin = ham.decode(kod)
                break
            except UnicodeDecodeError:
                metin = ham.decode("latin-1")
        try:
            ayrac = csv.Sniffer().sniff(metin[:5000], ";,\t|").delimiter
        except csv.Error:
            ayrac = ";" if metin.count(";") > metin.count(",") else ","
        return [(yol.stem, list(csv.reader(io.StringIO(metin), delimiter=ayrac)), None)], 0
    if uz == ".xls":
        import xlrd
        w = xlrd.open_workbook(str(yol))
        out = []
        for s in w.sheets():
            out.append((s.name, [[xlrd.xldate_as_datetime(c.value, w.datemode).strftime("%d.%m.%Y") if c.ctype == 3 else
                                  _hucre(int(c.value) if c.ctype == 2 and c.value == int(c.value) else c.value) if c.ctype in (1, 2) else ""
                                  for c in s.row(r)] for r in range(s.nrows)], None))
        return out, 0
    if uz not in (".xlsx", ".xlsm"):
        raise ValueError(f"{uz} için Microsoft Office veya LibreOffice gerekiyor.")
    import openpyxl
    d, f = openpyxl.load_workbook(yol, data_only=True), openpyxl.load_workbook(yol, read_only=True)
    out, bos = [], 0
    for s in d.worksheets:
        if s.sheet_state != "visible":
            continue
        formul = f[s.title].iter_rows(values_only=True)
        satir = []
        for r, fr in zip(s.iter_rows(), formul):
            satir.append([_hucre(h.value, h.number_format) for h in r])
            bos += sum(1 for h, x in zip(r, fr) if h.value is None and isinstance(x, str) and x.startswith("="))
        bir = [(a.min_col - 1, a.min_row - 1, a.max_col - 1, a.max_row - 1) for a in s.merged_cells.ranges]
        out.append((s.title, satir, bir))
    return out, bos


def _excel_yalin(yol: Path, yon: str) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.platypus import LongTable, NextPageTemplate, PageBreak, PageTemplate, BaseDocTemplate, Frame, Paragraph, Spacer, TableStyle

    sayfalar, bos = _excel_oku(yol)
    if bos:
        print(f"UYARI: {bos} formülün sonucu dosyada kayıtlı değil, boş çıktı. Dosyayı Excel'de açıp kaydedin.")
    yt, c, k = yazi_tipi(), io.BytesIO(), 12 * MM
    d = BaseDocTemplate(c, pagesize=A4, title=yol.stem)
    for ad, bo in (("dikey", A4), ("yatay", landscape(A4))):
        d.addPageTemplates(PageTemplate(ad, [Frame(k, k, bo[0] - 2 * k, bo[1] - 2 * k, 0, 0, 0, 0)], pagesize=bo))
    akis = []
    for ad, sat, bir in sayfalar:
        while sat and not any(x.strip() for x in sat[-1]):
            sat.pop()
        n = max((max((i + 1 for i, x in enumerate(r) if x.strip()), default=0) for r in sat), default=0)
        if not n:
            continue
        sat = [(r + [""] * n)[:n] for r in sat]
        gen = [min(170, max(22, max(max(stringWidth(p, yt + ("" if i else "-B"), 8) for p in (r[j].split("\n") or [""])) for i, r in enumerate(sat[:2000])) + 11)) for j in range(n)]
        sy = yon if yon in ("yatay", "dikey") else ("yatay" if sum(gen) > A4[0] - 2 * k else "dikey")
        en = (A4[1] if sy == "yatay" else A4[0]) - 2 * k
        olcek = min(1, max(0.68, en / sum(gen)))
        gen = [g * olcek for g in gen]
        # Hâlâ sığmayan sütunlar sonraki sayfaya taşar.
        grup, g = [], []
        for j in range(n):
            if g and sum(gen[x] for x in g) + gen[j] > en:
                grup.append(g)
                g = []
            g.append(j)
        grup.append(g)
        st = ParagraphStyle("h", fontName=yt, fontSize=8 * olcek, leading=10.5 * olcek)
        stb = ParagraphStyle("b", parent=st, fontName=yt + "-B")
        sayi = ParagraphStyle("s", parent=st, alignment=2)
        if akis:
            akis += [NextPageTemplate(sy), PageBreak()]
        else:
            d.pageTemplates.sort(key=lambda t: t.id != sy)
        for gi, g in enumerate(grup):
            if gi:
                akis.append(PageBreak())
            akis += [Paragraph(_kacis(ad) + (f" ({gi + 1}/{len(grup)})" if len(grup) > 1 else ""), ParagraphStyle("t", fontName=yt + "-B", fontSize=11, leading=15)), Spacer(1, 5)]
            v = [[Paragraph(_kacis(r[j]).replace("\n", "<br/>"), stb if i == 0 else sayi if re.fullmatch(r"[%-]?[\d.,]+", r[j]) else st) if r[j] else "" for j in g]
                 for i, r in enumerate(sat)]
            sp = [("SPAN", (g.index(a), b), (g.index(a2), b2)) for a, b, a2, b2 in bir or [] if a in g and a2 in g and b2 < len(sat) and b2 - b < 20]
            akis.append(LongTable(v, colWidths=[gen[j] for j in g], repeatRows=0 if any(s[1][1] == 0 and s[2][1] > 0 for s in sp) else 1, splitInRow=1, hAlign="LEFT", style=TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b5bdca")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), *sp])))
    if not akis:
        raise ValueError(f"{yol.name} içinde yazdırılacak veri yok.")
    d.build(akis)
    return c.getvalue()


# ---------- görsel ----------

def _gorsel(yol: Path, sayfa: str, yon: str, kenar: float) -> bytes:
    from PIL import Image, ImageOps, ImageSequence
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas

    if yol.suffix.lower() == ".svg":
        from evren_sdk import svg_png
        ham = svg_png(yol, 2400)
    else:
        ham = yol.read_bytes()
    asil = Image.open(io.BytesIO(ham))
    b, c = io.BytesIO(), None
    kareler = ImageSequence.Iterator(asil) if asil.format == "TIFF" else [asil]
    for im in kareler:
        dpi = im.info.get("dpi", (96, 96))[0]
        dpi = float(dpi) if 50 <= float(dpi or 0) <= 1200 else 96
        # Çevrilmesi gerekmeyen JPEG olduğu gibi gömülür, kalite kaybı olmaz.
        if asil.format == "JPEG" and im.getexif().get(0x0112, 1) == 1 and im.mode in ("RGB", "L"):
            kaynak, (g, y) = io.BytesIO(ham), im.size
        else:
            im = ImageOps.exif_transpose(im)
            g, y = im.size
            kaynak = io.BytesIO()
            if asil.format == "JPEG":
                im.convert("RGB").save(kaynak, "JPEG", quality=95)
            else:
                im = im.convert("RGBA")
                zemin = Image.new("RGB", im.size, "white")
                zemin.paste(im, mask=im.getchannel("A"))
                zemin.save(kaynak, "PNG")
            kaynak.seek(0)
        k = kenar * MM
        if sayfa == "gorsel":
            P = (g * 72 / dpi + 2 * k, y * 72 / dpi + 2 * k)
        else:
            P = (612, 792) if sayfa == "letter" else (210 * MM, 297 * MM)
            if yon == "yatay" or (yon != "dikey" and g > y):
                P = P[::-1]
        o = min((P[0] - 2 * k) / g, (P[1] - 2 * k) / y)
        c = c or Canvas(b, pagesize=P)
        c.setPageSize(P)
        c.drawImage(ImageReader(kaynak), (P[0] - g * o) / 2, (P[1] - y * o) / 2, g * o, y * o)
        c.showPage()
    c.save()
    return b.getvalue()


def pdf_yap(dosyalar: list, ayri: bool = False, sayfa_boyutu: str = "a4", yon: str = "otomatik", kenar_mm: float = 10,
            yontem: str = "otomatik", dosya_adi: str = "") -> str:
    """Word, Excel, PowerPoint ve görsellerden PDF üretir."""
    dosyalar = [dosyalar] if isinstance(dosyalar, str) else dosyalar
    if not dosyalar:
        raise ValueError("Dosya verilmedi.")
    out, notlar = [], []
    for ad in dosyalar:
        y = girdi_yolu(ad)
        uz = y.suffix.lower()
        if uz in GORSEL:
            veri, nasil = _gorsel(y, sayfa_boyutu, yon, max(0, float(kenar_mm))), ""
        elif uz in OFIS:
            veri = nasil = None
            if yontem != "yalin":
                veri, nasil = _office(y, OFIS[uz], yon), "Microsoft Office"
                if not veri:
                    veri, nasil = _libre(y), "LibreOffice"
            if not veri:
                if uz == ".docx":
                    veri = _word_yalin(y)
                elif OFIS[uz] == "excel":
                    veri = _excel_yalin(y, yon)
                else:
                    raise ValueError(f"{y.name} için bilgisayarda Microsoft Office veya LibreOffice bulunmalı.")
                nasil = "yalın yöntem"
                notlar.append(f"{y.name} Office olmadan çevrildi: yazı tipi, sayfa sonları, üst/alt bilgi, dipnot ve grafikler özgününden farklı veya eksik olabilir. Gözle denetleyin.")
        elif uz == ".pdf":
            raise ValueError(f"{y.name} zaten PDF. Birleştirmek için pdf_sayfa_birlestir kullanın.")
        else:
            raise ValueError(f"{y.name} desteklenmiyor. Word, Excel, PowerPoint, CSV veya görsel verin.")
        out.append((y, veri, nasil))
        print(f"{y.name} çevrildi" + (f" ({nasil})" if nasil else ""))
    if ayri or len(out) == 1:
        yollar = []
        for y, v, _ in out:
            h = cikti_yolu(dosya_adi if dosya_adi and len(out) == 1 else y.stem, "pdf")
            yaz(h, v)
            yollar.append(f"{h} ({len(pikepdf.open(io.BytesIO(v)).pages)} sayfa)")
        ilk = "PDF oluşturuldu:\n" + "\n".join(yollar)
    else:
        p = pikepdf.new()
        for _, v, _ in out:
            p.pages.extend(pikepdf.open(io.BytesIO(v)).pages)
        h = cikti_yolu(dosya_adi or "belgeler", "pdf")
        yaz(h, baytlar(p))
        ilk = f"PDF oluşturuldu: {h} ({len(p.pages)} sayfa, {len(out)} dosyadan)"
    return "\n".join([ilk, *notlar])
