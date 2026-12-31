"""Alışılmadık kayıtları yakalar

Kullanım: python kodlar/12-makine-ogrenmesi/ml_anomali.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.ensemble import IsolationForest
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya); X = d.select_dtypes("number"); d["puan"] = IsolationForest(random_state=0).fit(X).score_samples(X); print(d.nsmallest(5, "puan"))
