"""Ağaç haritası (treemap)

Kullanım: python kodlar/09-grafik/grafik_agac.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install squarify pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd, squarify
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya).groupby("urun")["tutar"].sum().sort_values(ascending=False); squarify.plot(d, label=[f"{i}\n{v:,.0f}" for i, v in d.items()], color=plt.cm.Set3.colors, pad=True); plt.axis("off"); plt.savefig("cikti/agac.png", dpi=150)
