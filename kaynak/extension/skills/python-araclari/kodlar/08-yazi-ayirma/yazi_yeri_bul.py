"""Resimde yazıların yerini kutular

Kullanım: python kodlar/08-yazi-ayirma/yazi_yeri_bul.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install pytesseract pillow
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pytesseract
from PIL import Image, ImageDraw
resim = A(1, "ornek/belge.png"); im = Image.open(resim).convert("RGB"); d = ImageDraw.Draw(im); v = pytesseract.image_to_data(im, lang="tur", output_type=pytesseract.Output.DICT)
for i, t in enumerate(v["text"]):
    if t.strip() and float(v["conf"][i]) > 40: x, y = v["left"][i], v["top"][i]; d.rectangle((x, y, x + v["width"][i], y + v["height"][i]), outline="red", width=2); print(t, (x, y))
im.save("cikti/yazi_yeri.png")
