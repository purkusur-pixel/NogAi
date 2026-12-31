"""Müşterileri gruplara ayırır, en iyi grup sayısını bulur

Kullanım: python kodlar/12-makine-ogrenmesi/ml_kumeleme.py [dosya]
  dosya: varsayılan ornek/musteri.csv
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
dosya = A(1, "ornek/musteri.csv"); d = pd.read_csv(dosya).select_dtypes("number"); X = StandardScaler().fit_transform(d); m = max((KMeans(k, n_init=5, random_state=0).fit(X) for k in range(2, 7)), key=lambda m: silhouette_score(X, m.labels_)); print(d.groupby(m.labels_).mean().round(1))
