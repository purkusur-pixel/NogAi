"""Modelleri birleştirip oylatır

Kullanım: python kodlar/12-makine-ogrenmesi/ml_topluluk.py
Kurulum: pip install scikit-learn pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.ensemble import RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.naive_bayes import GaussianNB
d = pd.read_csv(A(1, "ornek/musteri.csv")); m = StackingClassifier([("orman", RandomForestClassifier(random_state=0)), ("bayes", GaussianNB())], LogisticRegression()); print("Doğruluk:", cross_val_score(m, d.drop(columns="ayrildi"), d.ayrildi, cv=3).mean().round(3))
