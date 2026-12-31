"""Benzer zevklere göre öneri

Kullanım: python kodlar/12-makine-ogrenmesi/ml_film_oner.py [dosya] [kisi]
  dosya: varsayılan ornek/film.csv
  kisi: varsayılan Ali
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
dosya = A(1, "ornek/film.csv"); kisi = A(2, "Ali"); t = pd.read_csv(dosya).pivot_table(index="kisi", columns="film", values="puan"); o = t.sub(t.mean(axis=1), axis=0).fillna(0); b = pd.Series(cosine_similarity(o)[t.index.get_loc(kisi)], t.index).drop(kisi); s = o.drop(kisi).mul(b, axis=0).sum() / b.abs().sum(); print((t.loc[kisi].mean() + s[t.loc[kisi].isna()]).sort_values(ascending=False).round(2))
