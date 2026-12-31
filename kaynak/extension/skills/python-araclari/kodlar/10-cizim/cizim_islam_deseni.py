"""Sekiz köşeli yıldızlarla geometrik desen (SVG)

Kullanım: python kodlar/10-cizim/cizim_islam_deseni.py [n]
  n: varsayılan 5
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import math
n = int(A(1, "5")); b = 100; s = ""
for y in range(n):
    for x in range(n):
        p = " ".join(f"{b * x + 50 + (50 if i % 2 == 0 else 38.27) * math.cos(math.pi * i / 8):.1f},{b * y + 50 + (50 if i % 2 == 0 else 38.27) * math.sin(math.pi * i / 8):.1f}" for i in range(16)); s += f'<polygon points="{p}" fill="{"#0e7c86" if (x + y) % 2 else "#1d3f72"}" stroke="#e9c46a" stroke-width="3"/>'
open("cikti/desen.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n * b} {n * b}"><rect width="100%" height="100%" fill="#f4e9cd"/>{s}</svg>')
