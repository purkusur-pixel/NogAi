"""Hangi sütunun sonucu etkilediğini ölçer

Kullanım: python kodlar/12-makine-ogrenmesi/ml_ozellik_onemi.py [dosya] [hedef]
  dosya: varsayılan ornek/musteri.csv
  hedef: varsayılan ayrildi
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
dosya = A(1, "ornek/musteri.csv"); hedef = A(2, "ayrildi"); d = pd.read_csv(dosya); a, b, c, e = train_test_split(d.drop(columns=hedef), d[hedef], random_state=0); print(pd.Series(permutation_importance(RandomForestClassifier(random_state=0).fit(a, c), b, e, n_repeats=10, random_state=0).importances_mean, a.columns).sort_values(ascending=False).round(3))
