"""Adımlardan resimli Word kılavuzu yazar

Kullanım: python kodlar/03-kilavuz/kilavuz_word.py [dosya]
  dosya: varsayılan ornek/adimlar.json
Kurulum: pip install python-docx
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import json
from docx import Document
from docx.shared import Cm
dosya = A(1, "ornek/adimlar.json"); v = json.load(open(dosya, encoding="utf-8")); b = Document(); b.add_heading(v["baslik"], 0)
for i, a in enumerate(v["adimlar"], 1): b.add_heading(f"Adım {i}", 1); b.add_paragraph(a["aciklama"]); b.add_picture(a["resim"], width=Cm(15))
b.save("cikti/kilavuz.docx")
