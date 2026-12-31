"""PDF'e parola koyar

Kullanım: python kodlar/17-pdf-belge/pdf_sifrele.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pypdf cryptography
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pypdf import PdfWriter
dosya = A(1, "ornek/belge.pdf"); parola = os.getenv("PDF_PAROLA") or A(2, "degistir-beni"); w = PdfWriter(clone_from=dosya); w.encrypt(parola, algorithm="AES-256"); w.write("cikti/sifreli.pdf")
