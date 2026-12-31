"""Seçilen alanı aydınlık bırakıp gerisini karartır

Kullanım: python kodlar/02-ekran/ekran_spot.py [resim]
  resim: varsayılan ornek/ekran.png
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image, ImageDraw
resim = A(1, "ornek/ekran.png"); x, y, x2, y2 = map(int, A(2, "30,190,270,265").split(","))
im = Image.open(resim).convert("RGB"); m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((x, y, x2, y2), 14, fill=255)
Image.composite(im, im.point(lambda p: p * 0.35), m).save("cikti/spot.png")
