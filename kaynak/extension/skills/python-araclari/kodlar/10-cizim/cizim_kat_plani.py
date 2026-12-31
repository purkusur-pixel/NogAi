"""Oda ölçülerinden kat planı

Kullanım: python kodlar/10-cizim/cizim_kat_plani.py
Kurulum: pip install matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
O = [o.split(",") for o in A(1, "Salon,0,0,5,4;Mutfak,5,0,3,4;Yatak,0,4,4,3.5;Banyo,4,4,2,3.5;Çocuk,6,4,2,3.5").split(";")]; f, a = plt.subplots(figsize=(9, 8)); T = 0
for ad, *v in O: x, y, g, h = map(float, v); a.add_patch(plt.Rectangle((x, y), g, h, fill=False, lw=4)); a.text(x + g / 2, y + h / 2, f"{ad}\n{g:g}x{h:g} m\n{g * h:g} m²", ha="center", va="center"); T += g * h
a.autoscale(); a.set_aspect("equal"); a.axis("off"); a.set_title(f"Toplam {T:g} m²"); f.savefig("cikti/plan.png", dpi=150)
