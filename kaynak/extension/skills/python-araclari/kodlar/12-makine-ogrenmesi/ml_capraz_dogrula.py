"""Beş modeli çapraz doğrulamayla yarıştırır

Kullanım: python kodlar/12-makine-ogrenmesi/ml_capraz_dogrula.py [dosya] [hedef]
  dosya: varsayılan ornek/musteri.csv
  hedef: varsayılan ayrildi
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
dosya = A(1, "ornek/musteri.csv"); hedef = A(2, "ayrildi"); d = pd.read_csv(dosya)
for m in (LogisticRegression(), KNeighborsClassifier(), SVC(), RandomForestClassifier(), GradientBoostingClassifier()): s = cross_val_score(make_pipeline(StandardScaler(), m), d.drop(columns=hedef), d[hedef], cv=5); print(f"{type(m).__name__:28} {s.mean():.3f} ± {s.std():.3f}")
