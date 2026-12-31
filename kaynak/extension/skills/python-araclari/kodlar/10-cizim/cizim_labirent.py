"""Çözülebilir labirent üretir

Kullanım: python kodlar/10-cizim/cizim_labirent.py [n]
  n: varsayılan 20
Kurulum: pip install pillow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import random
from PIL import Image, ImageDraw
n = int(A(1, "20")); b = 24; z = Image.new("RGB", (n * b + 5, n * b + 5), "white"); d = ImageDraw.Draw(z)
for i in range(n + 1): d.line((2, i * b + 2, n * b + 2, i * b + 2), fill="black", width=3); d.line((i * b + 2, 2, i * b + 2, n * b + 2), fill="black", width=3)
Y = [(0, 0)]; g = {(0, 0)}
while Y:
    x, y = Y[-1]; k = [(x + a, y + c) for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < n and 0 <= y + c < n and (x + a, y + c) not in g]
    if not k: Y.pop(); continue
    p = random.choice(k); X, T = max(x, p[0]) * b + 2, max(y, p[1]) * b + 2; g.add(p); Y.append(p)
    d.line((X, T + 2, X, T + b - 2) if p[0] != x else (X + 2, T, X + b - 2, T), fill="white", width=3)
d.line((2, 4, 2, b), fill="white", width=3); d.line((n * b + 2, n * b - b + 4, n * b + 2, n * b), fill="white", width=3); z.save("cikti/labirent.png")
