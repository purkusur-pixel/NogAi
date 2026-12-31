"""Daha çok veri işe yarar mı, eğrisini çizer

Kullanım: python kodlar/12-makine-ogrenmesi/ml_ogrenme_egrisi.py
Kurulum: pip install scikit-learn matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import learning_curve
from sklearn.naive_bayes import GaussianNB
n, a, b = learning_curve(GaussianNB(), *load_digits(return_X_y=True), cv=5, train_sizes=[.1, .3, .5, .7, 1.0], shuffle=True, random_state=0); plt.plot(n, a.mean(1), "o-", label="Eğitim"); plt.plot(n, b.mean(1), "o-", label="Sınama"); plt.xlabel("Örnek"); plt.legend(); plt.savefig("cikti/ogrenme.png")
