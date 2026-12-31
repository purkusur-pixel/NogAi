"""Word belgesinden metin ve tablo çıkarır

Kullanım: python kodlar/17-pdf-belge/word_metin.py [dosya]
  dosya: varsayılan ornek/belge.docx
Kurulum: pip install python-docx
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from docx import Document
dosya = A(1, "ornek/belge.docx"); b = Document(dosya); print("\n".join(p.text for p in b.paragraphs))
for t in b.tables: print(*[" | ".join(h.text for h in s.cells) for s in t.rows], sep="\n")
