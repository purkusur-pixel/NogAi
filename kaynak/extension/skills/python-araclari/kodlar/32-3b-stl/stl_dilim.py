"""Modeli yatay dilimlere kesip SVG yapar (lazer kesim)

Kullanım: python kodlar/32-3b-stl/stl_dilim.py [dosya] [kat]
  dosya: varsayılan (boş)
  kat: varsayılan 4
Kurulum: pip install trimesh shapely networkx numpy opencv-contrib-python
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import numpy as np, trimesh as t
dosya = A(1, ""); kat = float(A(2, "4")); m = t.load_mesh(dosya) if dosya else t.creation.icosphere(4, 25); a, u = m.bounds; n = 0
for z in np.arange(a[2] + kat / 2, u[2], kat):
    k = m.section([0, 0, 1], [0, 0, z])
    if k is None: continue
    y = "".join("M" + " ".join(f"{x:.2f},{-w:.2f}" for x, w in q[:, :2]) + "Z" for q in k.discrete); n += 1; open(f"cikti/dilim_{n:02d}.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{u[0] - a[0]:.1f}mm" height="{u[1] - a[1]:.1f}mm" viewBox="{a[0]:.2f} {-u[1]:.2f} {u[0] - a[0]:.2f} {u[1] - a[1]:.2f}"><path d="{y}" fill="none" stroke="red" stroke-width="0.1"/></svg>')
print(n, "dilim,", kat, "mm malzeme")
