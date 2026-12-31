"""Adımlardan PDF kullanım kılavuzu üretir

Kullanım: python kodlar/03-kilavuz/kilavuz_pdf.py [dosya]
  dosya: varsayılan ornek/adimlar.json
Kurulum: pip install reportlab matplotlib pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import json
from matplotlib import font_manager
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics, ttfonts
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer
dosya = A(1, "ornek/adimlar.json"); v = json.load(open(dosya, encoding="utf-8")); pdfmetrics.registerFont(ttfonts.TTFont("D", font_manager.findfont("DejaVu Sans")))
B, N = ParagraphStyle("b", fontName="D", fontSize=22, leading=30, spaceAfter=14), ParagraphStyle("n", fontName="D", fontSize=12, leading=18, spaceAfter=6); ic = [Paragraph(v["baslik"], B)]
for i, a in enumerate(v["adimlar"], 1):
    g, h = ImageReader(a["resim"]).getSize(); ic.append(KeepTogether([Paragraph(f"{i}. {a['aciklama']}", N), Image(a["resim"], 440, 440 * h / g), Spacer(1, 18)]))
SimpleDocTemplate("cikti/kilavuz.pdf", title=v["baslik"]).build(ic, onFirstPage=lambda c, d: None, onLaterPages=lambda c, d: c.drawRightString(540, 30, str(d.page)))
