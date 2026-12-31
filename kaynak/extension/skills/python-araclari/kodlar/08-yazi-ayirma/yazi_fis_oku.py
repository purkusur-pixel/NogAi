"""Fiş yazısından toplam, tarih ve KDV'yi bulur

Kullanım: python kodlar/08-yazi-ayirma/yazi_fis_oku.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install pytesseract pillow
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re, pytesseract
from PIL import Image
resim = A(1, "ornek/belge.png"); m = pytesseract.image_to_string(Image.open(resim), lang="tur")
for ad, d in {"Toplam": r"(?i)toplam\D*([\d.]+,\d{2})", "KDV": r"(?i)kdv\D*([\d.]+,\d{2})", "Tarih": r"(\d{2}[./-]\d{2}[./-]\d{4})"}.items(): s = re.findall(d, m); print(ad + ":", s[-1] if s else "bulunamadı")
