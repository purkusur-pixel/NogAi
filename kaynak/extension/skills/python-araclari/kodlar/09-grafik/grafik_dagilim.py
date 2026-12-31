"""İki sayının ilişkisi ve eğilim çizgisi

Kullanım: python kodlar/09-grafik/grafik_dagilim.py [dosya] [x] [y]
  dosya: varsayılan ornek/ev.csv
  x: varsayılan m2
  y: varsayılan fiyat
Kurulum: pip install pandas matplotlib numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, numpy as np, pandas as pd
dosya = A(1, "ornek/ev.csv"); x = A(2, "m2"); y = A(3, "fiyat"); d = pd.read_csv(dosya); plt.scatter(d[x], d[y], alpha=.5); e = np.polyfit(d[x], d[y], 1); plt.plot(d[x], np.polyval(e, d[x]), "r"); plt.xlabel(x); plt.ylabel(y); plt.title(f"Korelasyon: {d[x].corr(d[y]):.2f}"); plt.savefig("cikti/dagilim.png", dpi=150)
