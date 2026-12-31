"""Markdown metinden Türkçe karakterleri doğru basan PDF üretir."""
from __future__ import annotations

import io
import os
import re
from pathlib import Path

from evren_sdk import cikti_yolu, girdi_yolu, svg_png

_AILE = None


def _yazi_tipi() -> str:
    """Türkçe harfleri içeren bir yazı tipi ailesi kaydeder."""
    global _AILE
    if _AILE:
        return _AILE
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    dj = Path("/usr/share/fonts/truetype/dejavu")
    adaylar = [
        ("Segoe", win, ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf")),
        ("Arial", win, ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf")),
        ("DejaVu", dj, ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf")),
        ("MacArial", Path("/System/Library/Fonts/Supplemental"),
         ("Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf", "Arial Bold Italic.ttf")),
    ]
    for ad, klasor, dosyalar in adaylar:
        if not (klasor / dosyalar[0]).exists():
            continue
        yollar = [klasor / d if (klasor / d).exists() else klasor / dosyalar[0] for d in dosyalar]
        for ek, y in zip(("", "-B", "-I", "-BI"), yollar):
            pdfmetrics.registerFont(TTFont(ad + ek, str(y)))
        pdfmetrics.registerFontFamily(ad, normal=ad, bold=ad + "-B", italic=ad + "-I", boldItalic=ad + "-BI")
        _AILE = ad
        return ad
    raise RuntimeError("Türkçe karakter içeren bir yazı tipi bulunamadı (Segoe UI, Arial veya DejaVu Sans).")


def _satir_ici(m: str) -> str:
    m = m.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    kodlar: list[str] = []

    def sakla(e):
        kodlar.append(e[1])
        return f"\x00{len(kodlar) - 1}\x00"

    m = re.sub(r"`([^`]+)`", sakla, m)
    m = re.sub(r"\[([^\]]+)\]\((https?://[^)\s\"]+)\)", r'<a href="\2" color="#1a56c4">\1</a>', m)
    m = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", m)
    m = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", m)
    return re.sub(r"\x00(\d+)\x00", lambda e: f'<font backColor="#eef1f6">{kodlar[int(e[1])]}</font>', m)


def _gorsel(yol: str, en_cok_g: float, en_cok_y: float, aciklama: str, stil):
    from reportlab.lib.utils import ImageReader
    from reportlab.platypus import Image, KeepTogether, Paragraph, Spacer

    p = girdi_yolu(yol)
    veri = svg_png(p, 1800) if p.suffix.lower() == ".svg" else p.read_bytes()
    if p.suffix.lower() == ".webp":
        from PIL import Image as Pil
        b = io.BytesIO()
        Pil.open(io.BytesIO(veri)).convert("RGBA").save(b, "PNG")
        veri = b.getvalue()
    g, y = ImageReader(io.BytesIO(veri)).getSize()
    oran = min(en_cok_g / g, en_cok_y / y)
    parcalar = [Image(io.BytesIO(veri), width=g * oran, height=y * oran)]
    if aciklama:
        parcalar += [Spacer(1, 4), Paragraph(_satir_ici(aciklama), stil)]
    return KeepTogether(parcalar)


def pdf_olustur(baslik: str, icerik: str, dosya_adi: str = "", alt_baslik: str = "",
                yazar: str = "", renk: str = "#1a56c4") -> str:
    """Markdown içerikten sayfa numaralı, düzenli bir PDF belgesi oluşturur.

    Args:
        baslik: Belgenin başlığı.
        icerik: Markdown gövde. Başlık (#, ##, ###), liste, numaralı liste, tablo, kod bloğu, alıntı, görsel (![açıklama](dosya.svg)) ve sayfa sonu (---) desteklenir.
        dosya_adi: Çıktı dosyasının adı. Boşsa başlıktan üretilir.
        alt_baslik: Başlığın altındaki kısa satır.
        yazar: Belge bilgisine ve başlığın altına yazılır.
        renk: Vurgu rengi, ör. #1a56c4.
    """
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (HRFlowable, ListFlowable, ListItem, PageBreak, Paragraph, Preformatted,
                                    SimpleDocTemplate, Spacer, Table, TableStyle)

    yt = _yazi_tipi()
    vurgu = colors.HexColor(renk if re.fullmatch(r"#[0-9a-fA-F]{6}", renk or "") else "#1a56c4")
    koyu, soluk, cizgi = colors.HexColor("#1b1f27"), colors.HexColor("#667085"), colors.HexColor("#d9dee7")
    S = lambda ad, **k: ParagraphStyle(ad, **{**dict(fontName=yt, fontSize=10.5, leading=16, textColor=koyu), **k})
    govde = S("g", spaceAfter=7)
    baslik_s = [S("h1", fontName=yt + "-B", fontSize=16, leading=21, spaceBefore=14, spaceAfter=6, keepWithNext=1),
                S("h2", fontName=yt + "-B", fontSize=13, leading=18, spaceBefore=11, spaceAfter=5, keepWithNext=1),
                S("h3", fontName=yt + "-B", fontSize=11, leading=16, spaceBefore=8, spaceAfter=3, textColor=vurgu, keepWithNext=1)]
    hucre, hucre_b = S("c", fontSize=9.2, leading=13), S("cb", fontSize=9.2, leading=13, fontName=yt + "-B", textColor=colors.white)
    kod = S("k", fontSize=8.6, leading=12.5)
    alinti = S("a", leftIndent=12, textColor=soluk, spaceAfter=8)
    altyazi = S("y", fontSize=8.8, leading=12, textColor=soluk, alignment=TA_CENTER, spaceAfter=8)

    hedef = cikti_yolu(dosya_adi or baslik, "pdf")
    belge = SimpleDocTemplate(str(hedef), pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm,
                              topMargin=20 * mm, bottomMargin=20 * mm, title=baslik, author=yazar or "")
    en, boy = belge.width, belge.height
    h = [Paragraph(_satir_ici(baslik), S("t", fontName=yt + "-B", fontSize=23, leading=29, spaceAfter=4))]
    if alt_baslik:
        h.append(Paragraph(_satir_ici(alt_baslik), S("s", fontSize=12, leading=17, textColor=soluk)))
    if yazar:
        h.append(Paragraph(_satir_ici(yazar), S("z", fontSize=9.5, leading=14, textColor=soluk)))
    h += [Spacer(1, 6), HRFlowable(width="100%", thickness=1.4, color=vurgu, spaceAfter=12)]

    satirlar = icerik.replace("\r\n", "\n").split("\n")
    i, n = 0, len(satirlar)
    liste_re = re.compile(r"^(\s*)([-*•]|\d+[.)])\s+(.*)$")
    while i < n:
        s = satirlar[i]
        t = s.strip()
        if not t:
            i += 1
        elif t.startswith("```"):
            i += 1
            blok = []
            while i < n and not satirlar[i].strip().startswith("```"):
                parca = satirlar[i].expandtabs(4)
                blok += [parca[k:k + 92] for k in range(0, len(parca), 92)] or [""]
                i += 1
            i += 1
            kt = Table([[Preformatted("\n".join(blok[k:k + 45]), kod)] for k in range(0, len(blok), 45)], colWidths=[en])
            kt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f6fa")),
                                    ("LEFTPADDING", (0, 0), (-1, -1), 9)]))
            h += [Spacer(1, 4), kt, Spacer(1, 10)]
        elif m := re.match(r"^(#{1,6})\s+(.*)$", t):
            h.append(Paragraph(_satir_ici(m[2]), baslik_s[min(len(m[1]), 3) - 1]))
            i += 1
        elif re.fullmatch(r"-{3,}|\*{3,}|\\pagebreak", t):
            h.append(PageBreak())
            i += 1
        elif m := re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", t):
            h.append(_gorsel(m[2].strip(), en, boy * 0.55, m[1], altyazi))
            i += 1
        elif t.startswith("|") and i + 1 < n and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", satirlar[i + 1]):
            tablo = []
            while i < n and satirlar[i].strip().startswith("|"):
                tablo.append([c.strip() for c in satirlar[i].strip().strip("|").split("|")])
                i += 1
            bas, veri = tablo[0], tablo[2:]
            k = len(bas)
            veri = [(r + [""] * k)[:k] for r in veri]
            agirlik = [max(6, min(40, max(len(r[c]) for r in [bas] + veri))) for c in range(k)]
            tb = Table([[Paragraph(_satir_ici(c), hucre_b) for c in bas]] +
                       [[Paragraph(_satir_ici(c), hucre) for c in r] for r in veri],
                       colWidths=[en * a / sum(agirlik) for a in agirlik], repeatRows=1)
            tb.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), vurgu), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBELOW", (0, 1), (-1, -1), 0.5, cizgi), ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f9fc")])]))
            h += [Spacer(1, 4), tb, Spacer(1, 12)]
        elif liste_re.match(s):
            ogeler, sirali = [], bool(re.match(r"^\s*\d", s))
            while i < n and (m := liste_re.match(satirlar[i])):
                if len(m[1]) < 2 and bool(re.match(r"\d", m[2])) != sirali:
                    break
                ogeler.append((len(m[1]) >= 2, m[3]))
                i += 1
            madde = S("m", spaceAfter=3)
            h.append(ListFlowable(
                [ListItem(Paragraph(_satir_ici(x), madde), leftIndent=32 if ic else 16,
                          **({"bulletColor": soluk} if ic else {})) for ic, x in ogeler],
                bulletType="1" if sirali else "bullet", start=None if sirali else "•",
                bulletFontName=yt, bulletFontSize=9.5, bulletColor=vurgu, leftIndent=16))
            h.append(Spacer(1, 6))
        elif t.startswith(">"):
            blok = []
            while i < n and satirlar[i].strip().startswith(">"):
                blok.append(satirlar[i].strip().lstrip("> "))
                i += 1
            h.append(Paragraph(_satir_ici(" ".join(blok)), alinti))
        else:
            blok = [t]
            i += 1
            while i < n and satirlar[i].strip() and not re.match(r"^\s*(#{1,6}\s|```|>|\||!\[|-{3,}$)", satirlar[i]) \
                    and not liste_re.match(satirlar[i]):
                blok.append(satirlar[i].strip())
                i += 1
            h.append(Paragraph(_satir_ici(" ".join(blok)), govde))

    def altlik(c, d):
        c.saveState()
        c.setFont(yt, 8.5)
        c.setFillColor(soluk)
        c.drawString(d.leftMargin, 11 * mm, baslik[:80])
        c.drawRightString(A4[0] - d.rightMargin, 11 * mm, str(d.page))
        c.restoreState()

    belge.build(h, onFirstPage=altlik, onLaterPages=altlik)
    return f"PDF oluşturuldu: {hedef} ({belge.page} sayfa)"


def pdf_metin_oku(dosya: str, ilk_sayfa: int = 1, son_sayfa: int = 0) -> str:
    """Bir PDF dosyasının metnini okur.

    Args:
        dosya: PDF dosyasının yolu.
        ilk_sayfa: Başlangıç sayfası.
        son_sayfa: Bitiş sayfası. 0 ise sona kadar.
    """
    from pypdf import PdfReader

    r = PdfReader(str(girdi_yolu(dosya)))
    toplam = len(r.pages)
    son = min(son_sayfa or toplam, toplam)
    out = [f"{toplam} sayfa. {ilk_sayfa}-{son} arası:"]
    for k in range(max(1, ilk_sayfa), son + 1):
        out.append(f"\n[Sayfa {k}]\n{r.pages[k - 1].extract_text() or '(metin yok, taranmış görüntü olabilir)'}")
    return "\n".join(out)
