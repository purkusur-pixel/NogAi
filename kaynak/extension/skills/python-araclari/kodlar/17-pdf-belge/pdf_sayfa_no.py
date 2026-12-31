"""Sayfa numarası ve üst yazı ekler

Kullanım: python kodlar/17-pdf-belge/pdf_sayfa_no.py [dosya] [ust]
  dosya: varsayılan ornek/belge.pdf
  ust: varsayılan Gizli - Şirket içi
Kurulum: pip install pypdf reportlab matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import io
from matplotlib import font_manager
from pypdf import PdfReader, PdfWriter
from reportlab.pdfbase import pdfmetrics, ttfonts
from reportlab.pdfgen import canvas
dosya = A(1, "ornek/belge.pdf"); ust = A(2, "Gizli - Şirket içi"); pdfmetrics.registerFont(ttfonts.TTFont("D", font_manager.findfont("DejaVu Sans"))); w = PdfWriter(clone_from=dosya)
for i, s in enumerate(w.pages, 1): g, h = float(s.mediabox.width), float(s.mediabox.height); b = io.BytesIO(); c = canvas.Canvas(b, (g, h)); c.setFont("D", 9); c.drawCentredString(g / 2, 24, f"{i} / {len(w.pages)}"); c.drawString(40, h - 26, ust); c.save(); s.merge_page(PdfReader(b).pages[0])
w.write("cikti/numarali.pdf")
