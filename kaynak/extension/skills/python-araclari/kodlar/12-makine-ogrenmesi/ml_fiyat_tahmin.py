"""Ev fiyatı tahmini (doğrusal regresyon)

Kullanım: python kodlar/12-makine-ogrenmesi/ml_fiyat_tahmin.py [dosya] [hedef]
  dosya: varsayılan ornek/ev.csv
  hedef: varsayılan fiyat
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
dosya = A(1, "ornek/ev.csv"); hedef = A(2, "fiyat"); d = pd.read_csv(dosya); X = d.drop(columns=hedef); a, b, c, e = train_test_split(X, d[hedef], random_state=0); m = LinearRegression().fit(a, c)
print("R2:", round(m.score(b, e), 3)); print("120 m2, 3 oda, 5 yaş:", round(m.predict(pd.DataFrame([[120, 3, 5]], columns=X.columns))[0]) if list(X) == ["m2", "oda", "yas"] else "")
