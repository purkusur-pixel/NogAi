"""Belgenin kenar boşluklarını kırpar

Kullanım: python kodlar/05-resim/resim_sayfa_kes.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image, ImageChops
resim = A(1, "ornek/belge.png"); im = Image.open(resim).convert("RGB"); k = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((0, 0)))).getbbox(); im.crop((max(k[0] - 20, 0), max(k[1] - 20, 0), k[2] + 20, k[3] + 20)).save("cikti/kirpik.png")
