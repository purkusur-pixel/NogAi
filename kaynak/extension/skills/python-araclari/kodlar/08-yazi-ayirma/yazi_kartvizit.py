"""Kartvizitten telefon, e-posta ve site çıkarır

Kullanım: python kodlar/08-yazi-ayirma/yazi_kartvizit.py [resim]
  resim: varsayılan ornek/ekran.png
Kurulum: pip install pytesseract pillow
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re, pytesseract
from PIL import Image
resim = A(1, "ornek/ekran.png"); m = pytesseract.image_to_string(Image.open(resim), lang="tur+eng"); print("E-posta:", re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", m)); print("Telefon:", re.findall(r"(?:\+90|0)?[ (]*\d{3}[ )]*\d{3} ?\d{2} ?\d{2}", m)); print("Site:", re.findall(r"www\.[\w.-]+", m))
