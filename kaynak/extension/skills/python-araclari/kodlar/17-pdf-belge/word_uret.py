"""Başlık, liste ve tablolu Word belgesi

Kullanım: python kodlar/17-pdf-belge/word_uret.py [dosya]
  dosya: varsayılan ornek/notlar.md
Kurulum: pip install python-docx
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from docx import Document
dosya = A(1, "ornek/notlar.md"); b = Document()
for s in open(dosya, encoding="utf-8").read().splitlines():
    if s.startswith("# "): b.add_heading(s[2:], 0)
    elif s.startswith("## "): b.add_heading(s[3:], 1)
    elif s.startswith("- "): b.add_paragraph(s[2:], style="List Bullet")
    elif s.strip(): b.add_paragraph(s)
b.save("cikti/belge.docx")
