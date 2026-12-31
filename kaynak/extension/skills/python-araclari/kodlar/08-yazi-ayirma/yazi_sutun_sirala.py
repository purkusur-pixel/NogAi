"""Çok sütunlu sayfayı doğru sırayla okur

Kullanım: python kodlar/08-yazi-ayirma/yazi_sutun_sirala.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install pytesseract pillow
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pytesseract
from PIL import Image
resim = A(1, "ornek/belge.png"); v = pytesseract.image_to_data(Image.open(resim), lang="tur", config="--psm 3", output_type=pytesseract.Output.DICT); B = {}
for i, t in enumerate(v["text"]):
    if t.strip(): b = B.setdefault(v["block_num"][i], [v["left"][i], v["top"][i], []]); b[2].append(t)
g = Image.open(resim).width
for x, y, m in sorted(B.values(), key=lambda b: (b[0] > g * .48, b[1])): print(" ".join(m), "\n")
