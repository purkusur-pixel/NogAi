"""Müşteri kaybını rastgele ormanla tahmin eder

Kullanım: python kodlar/12-makine-ogrenmesi/ml_rastgele_orman.py [dosya] [hedef]
  dosya: varsayılan ornek/musteri.csv
  hedef: varsayılan ayrildi
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
dosya = A(1, "ornek/musteri.csv"); hedef = A(2, "ayrildi"); d = pd.read_csv(dosya); a, b, c, e = train_test_split(d.drop(columns=hedef), d[hedef], stratify=d[hedef], random_state=0); print(classification_report(e, RandomForestClassifier(200, random_state=0).fit(a, c).predict(b)))
