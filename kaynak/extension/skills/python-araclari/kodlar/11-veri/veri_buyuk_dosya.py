"""Belleğe sığmayan CSV'yi parça parça toplar

Kullanım: python kodlar/11-veri/veri_buyuk_dosya.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
dosya = A(1, "ornek/satis.csv"); t = {}
for p in pd.read_csv(dosya, chunksize=50):
    for k, v in p.groupby("urun")["tutar"].sum().items(): t[k] = t.get(k, 0) + v
print(t)
