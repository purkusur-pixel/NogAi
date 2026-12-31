"""Taranmış PDF'i aranabilir yapar

Kullanım: python kodlar/17-pdf-belge/pdf_ocr.py [dosya]
  dosya: varsayılan ornek/taranmis.pdf
Kurulum: pip install pypdfium2 pytesseract pypdf
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import io, pypdfium2, pytesseract
from pypdf import PdfReader, PdfWriter
dosya = A(1, "ornek/taranmis.pdf"); w = PdfWriter()
for s in pypdfium2.PdfDocument(dosya): w.append(PdfReader(io.BytesIO(pytesseract.image_to_pdf_or_hocr(s.render(scale=3).to_pil(), lang=A(2, "tur")))))
w.write("cikti/aranabilir.pdf"); print(PdfReader("cikti/aranabilir.pdf").pages[0].extract_text()[:200])
