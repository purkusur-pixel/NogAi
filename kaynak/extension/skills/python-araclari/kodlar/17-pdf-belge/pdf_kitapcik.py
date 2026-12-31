"""A4 PDF'i katlanır kitapçık düzenine sokar

Kullanım: python kodlar/17-pdf-belge/pdf_kitapcik.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pypdf
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pypdf import PageObject, PdfReader, PdfWriter, Transformation
dosya = A(1, "ornek/belge.pdf"); S = list(PdfReader(dosya).pages); g, h = float(S[0].mediabox.width), float(S[0].mediabox.height)
while len(S) % 4: S.append(PageObject.create_blank_page(width=g, height=h))
w = PdfWriter(); n = len(S)
for i in range(n // 2):
    c = (n - 1 - i, i) if i % 2 == 0 else (i, n - 1 - i); y = PageObject.create_blank_page(width=h, height=g); o = g / h
    for j, k in enumerate(c): y.merge_transformed_page(S[k], Transformation().scale(o).translate(j * h / 2, (g - h * o) / 2))
    w.add_page(y)
w.write("cikti/kitapcik.pdf"); print("Çift taraflı, kısa kenardan çevirerek basın")
