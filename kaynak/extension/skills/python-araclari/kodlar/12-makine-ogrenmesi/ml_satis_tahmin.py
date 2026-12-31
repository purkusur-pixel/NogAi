"""Gelecek haftaların satış tahmini

Kullanım: python kodlar/12-makine-ogrenmesi/ml_satis_tahmin.py [dosya] [n]
  dosya: varsayılan ornek/satis.csv
  n: varsayılan 6
Kurulum: pip install pandas statsmodels matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
dosya = A(1, "ornek/satis.csv"); n = int(A(2, "6")); d = pd.read_csv(dosya, parse_dates=["tarih"]).set_index("tarih")["tutar"].resample("W").sum(); t = ExponentialSmoothing(d, trend="add", damped_trend=True).fit().forecast(n); d.plot(label="Gerçek"); t.plot(label="Tahmin", ls="--"); plt.legend(); plt.savefig("cikti/tahmin.png"); print(t.round())
