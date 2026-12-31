"""En iyi parametreleri arar

Kullanım: python kodlar/12-makine-ogrenmesi/ml_parametre_ara.py [dosya]
  dosya: varsayılan ornek/musteri.csv
Kurulum: pip install pandas scikit-learn scipy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from scipy.stats import randint
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import RandomizedSearchCV
dosya = A(1, "ornek/musteri.csv"); d = pd.read_csv(dosya); a = RandomizedSearchCV(RandomForestClassifier(random_state=0), {"n_estimators": randint(50, 200), "max_depth": randint(2, 12), "min_samples_leaf": randint(1, 15)}, n_iter=12, cv=3, random_state=0).fit(d.drop(columns="ayrildi"), d.ayrildi); print(a.best_params_, round(a.best_score_, 3))
