"""Görüntüye renkli arka plan, yuvarlak köşe ve gölge ekler

Kullanım: python kodlar/02-ekran/ekran_cerceve.py [resim] [renk]
  resim: varsayılan ornek/ekran.png
  renk: varsayılan #4f7cff
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image, ImageDraw, ImageFilter
resim = A(1, "ornek/ekran.png"); renk = A(2, "#4f7cff"); im = Image.open(resim).convert("RGB"); p = 70; g, h = im.size
m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, g - 1, h - 1), 18, fill=255)
z = Image.new("RGB", (g + 2 * p, h + 2 * p), renk); s = Image.new("L", z.size, 0); s.paste(m.point(lambda v: v // 2), (p, p + 12)); s = s.filter(ImageFilter.GaussianBlur(20))
z.paste("black", (0, 0), s); z.paste(im, (p, p), m); z.save("cikti/cerceveli.png")
