"""Resmi noktalı baskı (pop art) tarzına çevirir

Kullanım: python kodlar/05-resim/resim_mozaik.py [resim] [b]
  resim: varsayılan ornek/yuz.jpg
  b: varsayılan 10
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from PIL import Image, ImageDraw
resim = A(1, "ornek/yuz.jpg"); b = int(A(2, "10")); im = Image.open(resim).convert("RGB"); k = im.resize((im.width // b, im.height // b)); z = Image.new("RGB", im.size, "white"); d = ImageDraw.Draw(z)
for y in range(k.height):
    for x in range(k.width): p = k.getpixel((x, y)); r = b * .75 * (1 - sum(p) / 765) + 1; c = (x * b + b / 2, y * b + b / 2); d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=p)
z.save("cikti/noktali.png")
