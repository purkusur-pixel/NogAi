"""PDF'ten sayfa aralığı ayırır (1-3,5)

Kullanım: python kodlar/17-pdf-belge/pdf_bol.py [dosya] [aralik]
  dosya: varsayılan ornek/belge.pdf
  aralik: varsayılan 2
Kurulum: pip install pypdf
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pypdf import PdfReader, PdfWriter
dosya = A(1, "ornek/belge.pdf"); aralik = A(2, "2"); r = PdfReader(dosya); w = PdfWriter()
for p in aralik.split(","):
    b, _, s = p.partition("-")
    for i in range(int(b), int(s or b) + 1): w.add_page(r.pages[i - 1])
w.write("cikti/ayrilan.pdf")
