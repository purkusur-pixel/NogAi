"""Markdown metninden Türkçe PDF rapor üretir (kapak, sayfa no)

Kullanım: python kodlar/17-pdf-belge/pdf_rapor_uret.py [dosya] [yazar]
  dosya: varsayılan ornek/notlar.md
  yazar: varsayılan Hazırlayan: Ayşe Yılmaz
Kurulum: pip install reportlab matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import html, re
from matplotlib import font_manager as fm
from reportlab.lib.styles import ParagraphStyle as S
from reportlab.pdfbase import pdfmetrics, ttfonts
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer
dosya = A(1, "ornek/notlar.md"); yazar = A(2, "Hazırlayan: Ayşe Yılmaz"); pdfmetrics.registerFont(ttfonts.TTFont("D", fm.findfont("DejaVu Sans"))); pdfmetrics.registerFont(ttfonts.TTFont("DB", fm.findfont(fm.FontProperties(family="DejaVu Sans", weight="bold")))); pdfmetrics.registerFontFamily("D", "D", "DB", "D", "DB")
K = {"# ": S("k", fontName="DB", fontSize=30, leading=38, textColor="#14365f"), "## ": S("b", fontName="DB", fontSize=17, leading=24, spaceBefore=16, spaceAfter=6, textColor="#1f5fd0"), "- ": S("m", fontName="D", fontSize=11.5, leading=18, leftIndent=16, bulletIndent=4), "": S("n", fontName="D", fontSize=11.5, leading=18, spaceAfter=8)}; ic = [Spacer(1, 230)]
for s in open(dosya, encoding="utf-8").read().splitlines():
    if not s.strip(): continue
    k = next(k for k in ("## ", "# ", "- ", "") if s.startswith(k)); m = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(s[len(k):])); ic.append(Paragraph(m, K[k], bulletText="•" if k == "- " else None))
    if k == "# ": ic += [Spacer(1, 14), Paragraph(yazar, K[""]), PageBreak()]
def alt(c, d): c.setFont("D", 9); c.drawCentredString(297, 28, str(d.page))
SimpleDocTemplate("cikti/rapor.pdf", title=os.path.basename(dosya)).build(ic, onLaterPages=alt)
