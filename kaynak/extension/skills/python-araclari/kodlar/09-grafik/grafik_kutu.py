"""Gruplara göre kutu grafiği

Kullanım: python kodlar/09-grafik/grafik_kutu.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas matplotlib seaborn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd, seaborn as sns
dosya = A(1, "ornek/satis.csv"); sns.boxplot(pd.read_csv(dosya), x="urun", y="tutar", color="#9cc2ff"); plt.savefig("cikti/kutu.png", dpi=150)
