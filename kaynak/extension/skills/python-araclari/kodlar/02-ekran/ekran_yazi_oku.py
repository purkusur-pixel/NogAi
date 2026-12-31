"""Ekrandaki yazıyı metne çevirir

Kullanım: python kodlar/02-ekran/ekran_yazi_oku.py
Kurulum: pip install mss pytesseract pillow
Gerekir: ekran, Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import mss, pytesseract
from PIL import Image
with mss.mss() as s: k = s.grab(s.monitors[0]); print(pytesseract.image_to_string(Image.frombytes("RGB", k.size, k.rgb), lang=A(1, "tur")))
