"""XGBoost ile sınıflandırma, erken durdurmalı

Kullanım: python kodlar/12-makine-ogrenmesi/ml_xgboost.py [dosya] [hedef]
  dosya: varsayılan ornek/musteri.csv
  hedef: varsayılan ayrildi
Kurulum: pip install pandas xgboost scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
dosya = A(1, "ornek/musteri.csv"); hedef = A(2, "ayrildi"); d = pd.read_csv(dosya); a, b, c, e = train_test_split(d.drop(columns=hedef), d[hedef], random_state=0); m = XGBClassifier(n_estimators=500, learning_rate=.05, early_stopping_rounds=20, eval_metric="auc").fit(a, c, eval_set=[(b, e)], verbose=False); print("AUC:", round(m.best_score, 3), "| ağaç:", m.best_iteration)
