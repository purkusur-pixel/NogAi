"""PDF'in içindeki resimleri çıkarır

Kullanım: python kodlar/17-pdf-belge/pdf_resim_al.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pypdf pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pypdf import PdfReader
dosya = A(1, "ornek/belge.pdf"); n = 0
for i, s in enumerate(PdfReader(dosya).pages, 1):
    for r in s.images: n += 1; open(f"cikti/s{i}_{os.path.basename(r.name)}", "wb").write(r.data)
print(n, "resim")
