"""Harf tablosunda kelime avı çalışma kâğıdı

Kullanım: python kodlar/24-egitim/egt_kelime_avi.py
Kurulum: pip install pillow matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


import random
from PIL import Image, ImageDraw
K = [k.replace("i", "İ").upper() for k in A(1, "python,veri,model,dosya,ekran,yazılım").split(",")]; n = max(14, max(map(len, K)) + 2); G = {}; random.seed(3)
for k in sorted(K, key=len, reverse=True):
    for _ in range(500):
        dx, dy = random.choice([(1, 0), (0, 1), (1, 1)]); x, y = random.randrange(n), random.randrange(n); P = [(x + i * dx, y + i * dy) for i in range(len(k))]
        if P[-1][0] < n and P[-1][1] < n and all(G.get(p, h) == h for p, h in zip(P, k)): G.update(zip(P, k)); break
z = Image.new("RGB", (n * 50 + 40, n * 50 + 120), "white"); d = ImageDraw.Draw(z)
for y in range(n):
    for x in range(n): d.text((45 + x * 50, 45 + y * 50), G.get((x, y), random.choice("ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ")), font=yazitipi(28), fill="black", anchor="mm")
d.text((20, n * 50 + 60), ", ".join(K), font=yazitipi(20), fill="#1f5fd0"); z.save("cikti/kelime_avi.png")
