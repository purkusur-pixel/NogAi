"""Olayları zaman çizelgesine dizer

Kullanım: python kodlar/10-cizim/cizim_zaman_cizelgesi.py
Kurulum: pip install matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
O = [o.split("=") for o in A(1, "1919=Samsun'a çıkış;1920=Meclisin açılışı;1922=Büyük Taarruz;1923=Cumhuriyet").split(";")]; f, a = plt.subplots(figsize=(11, 4)); a.axhline(0, color="k")
for i, (y, t) in enumerate(O): h = 1 if i % 2 else -1; a.plot([int(y)] * 2, [0, h * .6], color="gray"); a.plot(int(y), 0, "o", ms=10); a.text(int(y), h * .7, f"{y}\n{t}", ha="center", va="bottom" if h > 0 else "top")
a.set_ylim(-1.6, 1.6); a.margins(x=.15); a.axis("off"); f.savefig("cikti/zaman.png", dpi=150)
