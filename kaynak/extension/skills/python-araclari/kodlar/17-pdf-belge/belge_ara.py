"""Klasördeki PDF, Word ve metinlerde kelime arar

Kullanım: python kodlar/17-pdf-belge/belge_ara.py [klasor] [kelime]
  klasor: varsayılan ornek
  kelime: varsayılan Ankara
Kurulum: pip install pypdf python-docx
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import glob
from docx import Document
from pypdf import PdfReader
klasor = A(1, "ornek"); kelime = A(2, "Ankara").lower()
for p in sorted(glob.glob(klasor + "/**/*.*", recursive=True)):
    try: m = {"pdf": lambda: " ".join(s.extract_text() for s in PdfReader(p).pages), "docx": lambda: " ".join(x.text for x in Document(p).paragraphs), "txt": lambda: open(p, encoding="utf-8").read(), "md": lambda: open(p, encoding="utf-8").read()}[p.rsplit(".", 1)[-1]]()
    except KeyError: continue
    i = m.lower().find(kelime)
    if i >= 0: print(p, "...", " ".join(m[max(i - 40, 0):i + 60].split()), "...")
