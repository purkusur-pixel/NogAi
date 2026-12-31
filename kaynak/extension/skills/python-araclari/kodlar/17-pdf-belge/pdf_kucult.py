"""PDF'teki resimleri sıkıştırıp dosyayı küçültür

Kullanım: python kodlar/17-pdf-belge/pdf_kucult.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pypdf pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pypdf import PdfWriter
dosya = A(1, "ornek/belge.pdf"); w = PdfWriter(clone_from=dosya)
for s in w.pages:
    for r in s.images:
        if r.image: r.replace(r.image.convert("RGB"), quality=60)
for s in w.pages: s.compress_content_streams()
w.compress_identical_objects(); w.write("cikti/kucuk.pdf"); print(os.path.getsize(dosya), "->", os.path.getsize("cikti/kucuk.pdf"))
