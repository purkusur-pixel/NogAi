"""Az örnekli sınıfı SMOTE ile dengeler

Kullanım: python kodlar/12-makine-ogrenmesi/ml_dengesiz.py
Kurulum: pip install imbalanced-learn scikit-learn
"""
import os, sys


from collections import Counter
from imblearn.over_sampling import SMOTE
from sklearn.datasets import make_classification
X, y = make_classification(1000, weights=[.95], random_state=0); print("Önce:", Counter(y.tolist())); print("Sonra:", Counter(SMOTE(random_state=0).fit_resample(X, y)[1].tolist()))
