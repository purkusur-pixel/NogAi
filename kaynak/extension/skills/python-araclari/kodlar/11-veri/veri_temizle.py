"""Tekrarları siler, boşlukları doldurur, tipleri düzeltir

Kullanım: python kodlar/11-veri/veri_temizle.py [dosya]
  dosya: varsayılan ornek/kirli.csv
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
dosya = A(1, "ornek/kirli.csv"); d = pd.read_csv(dosya); n = len(d); d = d.drop_duplicates()
for s in d: d[s] = d[s].fillna(d[s].median()) if pd.api.types.is_numeric_dtype(d[s]) else d[s].str.strip().fillna("Bilinmiyor")
d.to_csv("cikti/temiz.csv", index=False, encoding="utf-8-sig"); print(f"{n} satırdan {len(d)} kaldı")
