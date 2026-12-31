"""Yüzdeli halka grafik

Kullanım: python kodlar/09-grafik/grafik_pasta.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya).groupby("sehir")["tutar"].sum(); plt.pie(d, labels=d.index, autopct="%%%.0f", wedgeprops={"width": .45}, pctdistance=.78); plt.savefig("cikti/pasta.png", dpi=150)
