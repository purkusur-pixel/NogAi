"""PDF formunu doldurur

Kullanım: python kodlar/17-pdf-belge/pdf_form_doldur.py [dosya]
  dosya: varsayılan ornek/form.pdf
Kurulum: pip install pypdf
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pypdf import PdfWriter
dosya = A(1, "ornek/form.pdf"); w = PdfWriter(clone_from=dosya); w.update_page_form_field_values(w.pages[0], dict(x.split("=") for x in A(2, "ad=Ayse Yilmaz").split(";")), auto_regenerate=False); w.write("cikti/dolu_form.pdf"); print(list(w.get_fields() or []))
