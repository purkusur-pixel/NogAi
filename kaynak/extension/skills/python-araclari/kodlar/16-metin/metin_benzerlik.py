"""İki metnin ne kadar benzediğini ölçer

Kullanım: python kodlar/16-metin/metin_benzerlik.py [bir] [iki]
  bir: varsayılan ornek/metin.txt
  iki: varsayılan ornek/metin2.txt
Kurulum: pip install scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from sklearn.feature_extraction.text import TfidfVectorizer
bir = A(1, "ornek/metin.txt"); iki = A(2, "ornek/metin2.txt"); X = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(open(p, encoding="utf-8").read() for p in (bir, iki)); print(f"Benzerlik: %{(X[0] @ X[1].T).toarray()[0, 0] * 100:.1f}")
