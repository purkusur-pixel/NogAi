"""Sayıların dağılımı ve ortalama çizgisi

Kullanım: python kodlar/09-grafik/grafik_histogram.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya)[A(2, "tutar")]; plt.hist(d, 25, edgecolor="white"); plt.axvline(d.mean(), color="r", label=f"Ortalama {d.mean():.0f}"); plt.axvline(d.median(), color="k", ls="--", label=f"Ortanca {d.median():.0f}"); plt.legend(); plt.savefig("cikti/histogram.png", dpi=150)
