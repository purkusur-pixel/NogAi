"""Resimden ICO simgesi üretir

Kullanım: python kodlar/05-resim/resim_simge.py [resim]
  resim: varsayılan ornek/yuz.jpg
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image, ImageOps
resim = A(1, "ornek/yuz.jpg"); ImageOps.fit(Image.open(resim).convert("RGBA"), (256, 256)).save("cikti/simge.ico", sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
