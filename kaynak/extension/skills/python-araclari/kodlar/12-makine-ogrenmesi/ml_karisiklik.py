"""Karışıklık matrisi çizer

Kullanım: python kodlar/12-makine-ogrenmesi/ml_karisiklik.py
Kurulum: pip install scikit-learn matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.metrics import ConfusionMatrixDisplay
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
a, b, c, e = train_test_split(*load_digits(return_X_y=True), random_state=0); ConfusionMatrixDisplay.from_predictions(e, SVC().fit(a, c).predict(b)); plt.savefig("cikti/karisiklik.png", dpi=150)
