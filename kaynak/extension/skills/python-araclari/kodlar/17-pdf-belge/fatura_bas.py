"""Kalemlerden proforma fatura PDF'i basar

Kullanım: python kodlar/17-pdf-belge/fatura_bas.py [musteri] [kdv]
  musteri: varsayılan Örnek Müşteri Ltd.
  kdv: varsayılan 20
Kurulum: pip install reportlab matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from decimal import ROUND_HALF_UP, Decimal as D
from matplotlib import font_manager
from reportlab.lib.styles import ParagraphStyle as S
from reportlab.pdfbase import pdfmetrics, ttfonts
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table
musteri = A(1, "Örnek Müşteri Ltd."); K = [k.split(":") for k in A(2, "Defter:10:45.50;Kalem:20:12").split(";")]; kdv = D(A(3, "20")); q = lambda x: x.quantize(D("0.01"), ROUND_HALF_UP); y = lambda x: f"{q(x):,}".translate(str.maketrans(",.", ".,")) + " TL"
pdfmetrics.registerFont(ttfonts.TTFont("D", font_manager.findfont("DejaVu Sans"))); R = [[a, n, y(D(f)), y(D(n) * D(f))] for a, n, f in K]; t = sum(D(n) * D(f) for _, n, f in K); v = q(t * kdv / 100)
SimpleDocTemplate("cikti/proforma.pdf").build([Paragraph("PROFORMA FATURA", S("b", fontName="D", fontSize=20, leading=30)), Paragraph(musteri, S("n", fontName="D", fontSize=12, leading=20)), Spacer(1, 16), Table([["Ürün", "Adet", "Birim", "Tutar"]] + R + [["", "", "Ara toplam", y(t)], ["", "", f"KDV %{kdv}", y(v)], ["", "", "Genel toplam", y(t + v)]], colWidths=[190, 60, 110, 110], style=[("FONTNAME", (0, 0), (-1, -1), "D"), ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("LINEBELOW", (0, 0), (-1, len(R)), .6, "#999999"), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])]); print("Toplam:", y(t + v), "(resmî e-Fatura yerine geçmez)")
