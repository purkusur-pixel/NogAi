"""Yorumların olumlu/olumsuz olduğunu öğrenir

Kullanım: python kodlar/12-makine-ogrenmesi/ml_duygu.py [dosya] [y]
  dosya: varsayılan ornek/yorum.csv
  y: varsayılan Ürün çok kötü çıktı
Kurulum: pip install pandas scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
dosya = A(1, "ornek/yorum.csv"); d = pd.read_csv(dosya); m = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5)), LogisticRegression(C=10)).fit(d.yorum, d.puan); y = A(2, "Ürün çok kötü çıktı"); p = m.predict_proba([y])[0, 1]; print(y, "->", "olumlu" if p > .5 else "olumsuz", f"%{max(p, 1 - p) * 100:.0f}")
