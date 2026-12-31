"""CSV'den tablo ve grafikli PDF raporu

Kullanım: python kodlar/17-pdf-belge/pdf_tablo_rapor.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install reportlab pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
from matplotlib import font_manager as fm
from reportlab.lib.styles import ParagraphStyle as S
from reportlab.pdfbase import pdfmetrics, ttfonts
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table
dosya = A(1, "ornek/satis.csv"); pdfmetrics.registerFont(ttfonts.TTFont("D", fm.findfont("DejaVu Sans"))); d = pd.read_csv(dosya); o = d.groupby("urun").agg(adet=("adet", "sum"), tutar=("tutar", "sum")).reset_index(); o.plot.bar(x="urun", y="tutar", rot=0, legend=False, figsize=(7, 3), color="#1f5fd0"); plt.tight_layout(); plt.savefig("cikti/_g.png", dpi=180)
t = Table([["Ürün", "Adet", "Tutar (TL)"]] + [[r.urun, r.adet, f"{r.tutar:,.0f}".replace(",", ".")] for r in o.itertuples()], colWidths=[180, 100, 140], style=[("FONTNAME", (0, 0), (-1, -1), "D"), ("BACKGROUND", (0, 0), (-1, 0), "#1f5fd0"), ("TEXTCOLOR", (0, 0), (-1, 0), "white"), ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("LINEBELOW", (0, 0), (-1, -1), .5, "#cccccc"), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)])
SimpleDocTemplate("cikti/satis_raporu.pdf").build([Paragraph("Satış Raporu", S("b", fontName="D", fontSize=22, leading=32)), Spacer(1, 12), t, Spacer(1, 20), Image("cikti/_g.png", 440, 189)])
