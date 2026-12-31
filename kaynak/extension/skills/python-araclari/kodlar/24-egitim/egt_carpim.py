"""Yazdırılabilir çarpma alıştırması PDF'i

Kullanım: python kodlar/24-egitim/egt_carpim.py
Kurulum: pip install reportlab
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import random
from reportlab.pdfgen import canvas
random.seed(A(1, "1")); c = canvas.Canvas("cikti/carpim.pdf"); S = [(random.randint(2, 9), random.randint(2, 9)) for _ in range(40)]
for sayfa in (False, True):
    c.setFont("Helvetica-Bold", 16); c.drawString(60, 790, "Cevaplar" if sayfa else "Carpma Alistirmasi"); c.setFont("Helvetica", 14)
    for i, (a, b) in enumerate(S): c.drawString(60 + i % 4 * 125, 740 - i // 4 * 65, f"{a} x {b} = {a * b if sayfa else '____'}")
    c.showPage()
c.save()
