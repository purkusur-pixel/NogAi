"""Resmi harflerle çizer

Kullanım: python kodlar/05-resim/resim_ascii.py [resim] [en]
  resim: varsayılan ornek/yuz.jpg
  en: varsayılan 80
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from PIL import Image
resim = A(1, "ornek/yuz.jpg"); en = int(A(2, "80")); im = Image.open(resim).convert("L"); im = im.resize((en, int(im.height / im.width * en * .5)))
for y in range(im.height): print("".join(" .:-=+*#%@"[im.getpixel((x, y)) * 9 // 255] for x in range(en)))
