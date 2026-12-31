"""PDF dosyalarını birleştirir

Kullanım: python kodlar/17-pdf-belge/pdf_birlestir.py
Kurulum: pip install pypdf
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

from pypdf import PdfWriter
w = PdfWriter()
for p in sys.argv[1:] or ["ornek/belge.pdf", "ornek/form.pdf"]: w.append(p)
w.write("cikti/birlesik.pdf"); print(len(w.pages), "sayfa")
