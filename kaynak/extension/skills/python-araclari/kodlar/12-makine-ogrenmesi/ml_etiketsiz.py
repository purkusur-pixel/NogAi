"""Az etiketle, çok etiketsiz veriden öğrenir

Kullanım: python kodlar/12-makine-ogrenmesi/ml_etiketsiz.py
Kurulum: pip install scikit-learn numpy
"""
import os, sys


import numpy as np
from sklearn.datasets import load_digits
from sklearn.semi_supervised import LabelSpreading
X, y = load_digits(return_X_y=True); r = np.random.default_rng(0); g = y.copy(); g[r.random(len(y)) > .05] = -1; m = LabelSpreading(kernel="knn", n_neighbors=7).fit(X / 16, g); print(f"Etiketli: {(g >= 0).sum()} | Doğruluk: {(m.transduction_ == y)[g < 0].mean():.3f}")
