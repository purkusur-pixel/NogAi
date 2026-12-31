"""Modelin kararını SHAP ile açıklar

Kullanım: python kodlar/12-makine-ogrenmesi/ml_shap.py
Kurulum: pip install shap xgboost pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd, shap
from xgboost import XGBRegressor
d = pd.read_csv(A(1, "ornek/ev.csv")); X = d.drop(columns="fiyat").astype(float); m = XGBRegressor(n_estimators=80).fit(X, d.fiyat); s = shap.TreeExplainer(m)(X); shap.plots.beeswarm(s, show=False); plt.savefig("cikti/shap.png", bbox_inches="tight")
