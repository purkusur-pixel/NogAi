"""PDF'ten metni çıkarır

Kullanım: python kodlar/17-pdf-belge/pdf_metin.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pypdf
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pypdf import PdfReader
dosya = A(1, "ornek/belge.pdf"); m = "\n\n".join(s.extract_text() for s in PdfReader(dosya).pages); open("cikti/pdf_metin.txt", "w", encoding="utf-8").write(m); print(m[:500])
