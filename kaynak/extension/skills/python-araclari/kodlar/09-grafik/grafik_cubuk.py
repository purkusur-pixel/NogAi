"""Sıralı, değer etiketli çubuk grafik

Kullanım: python kodlar/09-grafik/grafik_cubuk.py [dosya] [grup] [deger]
  dosya: varsayılan ornek/satis.csv
  grup: varsayılan urun
  deger: varsayılan tutar
Kurulum: pip install pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
dosya = A(1, "ornek/satis.csv"); grup = A(2, "urun"); deger = A(3, "tutar"); d = pd.read_csv(dosya).groupby(grup)[deger].sum().sort_values(); a = d.plot.barh(figsize=(8, 4), color="#1f5fd0"); a.bar_label(a.containers[0], fmt="{:,.0f}", padding=4); a.spines[["top", "right"]].set_visible(False); plt.tight_layout(); plt.savefig("cikti/cubuk.png", dpi=150)
