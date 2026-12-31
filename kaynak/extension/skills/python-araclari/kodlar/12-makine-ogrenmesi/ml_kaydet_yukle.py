"""Modeli dosyaya kaydedip geri yükler

Kullanım: python kodlar/12-makine-ogrenmesi/ml_kaydet_yukle.py
Kurulum: pip install scikit-learn joblib pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import joblib, pandas as pd
from sklearn.ensemble import RandomForestRegressor
d = pd.read_csv(A(1, "ornek/ev.csv")); joblib.dump(RandomForestRegressor(50).fit(d.drop(columns="fiyat"), d.fiyat), "cikti/model.joblib"); m = joblib.load("cikti/model.joblib"); print(m.predict(d.drop(columns="fiyat").head(2)).round())
