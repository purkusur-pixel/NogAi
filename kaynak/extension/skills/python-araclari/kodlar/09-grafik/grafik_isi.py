"""Çapraz tablo ısı haritası

Kullanım: python kodlar/09-grafik/grafik_isi.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas matplotlib seaborn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd, seaborn as sns
dosya = A(1, "ornek/satis.csv"); sns.heatmap(pd.read_csv(dosya).pivot_table(index="urun", columns="sehir", values="tutar", aggfunc="sum"), annot=True, fmt=",.0f", cmap="Blues"); plt.tight_layout(); plt.savefig("cikti/isi_haritasi.png", dpi=150)
