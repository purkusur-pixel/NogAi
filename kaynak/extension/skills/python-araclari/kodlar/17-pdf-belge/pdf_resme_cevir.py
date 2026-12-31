"""PDF sayfalarını PNG yapar

Kullanım: python kodlar/17-pdf-belge/pdf_resme_cevir.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pypdfium2 pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pypdfium2
dosya = A(1, "ornek/belge.pdf")
for i, s in enumerate(pypdfium2.PdfDocument(dosya), 1): s.render(scale=2).to_pil().save(f"cikti/pdf_sayfa{i}.png")
