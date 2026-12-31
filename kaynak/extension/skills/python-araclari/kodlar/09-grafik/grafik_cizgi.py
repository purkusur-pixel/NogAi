"""Zamana göre çizgi grafik

Kullanım: python kodlar/09-grafik/grafik_cizgi.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya, parse_dates=["tarih"]).set_index("tarih")["tutar"].resample("W").sum(); d.plot(figsize=(10, 5), lw=2, title="Haftalık satış", ylabel="TL"); plt.grid(alpha=.3); plt.tight_layout(); plt.savefig("cikti/cizgi.png", dpi=150)
