"""Şablondan her kişiye ayrı Word

Kullanım: python kodlar/17-pdf-belge/word_toplu_mektup.py [sablon]
  sablon: varsayılan ornek/sablon.docx
Kurulum: pip install docxtpl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from docxtpl import DocxTemplate
sablon = A(1, "ornek/sablon.docx"); K = [dict(zip(("ad", "sehir"), k.split(":"))) for k in A(2, "Ayşe:Ankara,Mehmet:İzmir").split(",")]
for k in K: t = DocxTemplate(sablon); t.render(k); t.save(f"cikti/mektup_{k['ad']}.docx")
