"""PDF'te metin ile resimleri ayrı ayrı çıkarır

Kullanım: python kodlar/08-yazi-ayirma/yazi_pdf_sekil_ayir.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pdfplumber
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pdfplumber
dosya = A(1, "ornek/belge.pdf")
with pdfplumber.open(dosya) as p:
    for i, s in enumerate(p.pages, 1):
        open(f"cikti/sayfa{i}.txt", "w", encoding="utf-8").write(s.extract_text() or "")
        for j, r in enumerate(s.images): s.crop((max(r["x0"], 0), max(r["top"], 0), min(r["x1"], s.width), min(r["bottom"], s.height))).to_image(200).save(f"cikti/sayfa{i}_resim{j}.png")
        print(f"Sayfa {i}: {len(s.images)} resim, {len(s.find_tables())} tablo")
