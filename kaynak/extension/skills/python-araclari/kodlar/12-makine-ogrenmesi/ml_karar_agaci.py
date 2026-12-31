"""Karar ağacı kurallarını okunur yazar

Kullanım: python kodlar/12-makine-ogrenmesi/ml_karar_agaci.py [dosya] [hedef]
  dosya: varsayılan ornek/musteri.csv
  hedef: varsayılan ayrildi
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.tree import DecisionTreeClassifier, export_text
dosya = A(1, "ornek/musteri.csv"); hedef = A(2, "ayrildi"); d = pd.read_csv(dosya); X = d.drop(columns=hedef); print(export_text(DecisionTreeClassifier(max_depth=3, random_state=0).fit(X, d[hedef]), feature_names=list(X)))
