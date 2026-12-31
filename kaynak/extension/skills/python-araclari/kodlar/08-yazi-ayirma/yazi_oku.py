"""Resimdeki yazıyı metne çevirir (OCR)

Kullanım: python kodlar/08-yazi-ayirma/yazi_oku.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install pytesseract pillow
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pytesseract
from PIL import Image
resim = A(1, "ornek/belge.png"); m = pytesseract.image_to_string(Image.open(resim), lang=A(2, "tur")); print(m); open("cikti/okunan.txt", "w", encoding="utf-8").write(m)
