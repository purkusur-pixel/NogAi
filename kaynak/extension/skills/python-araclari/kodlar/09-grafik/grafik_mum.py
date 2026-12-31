"""Fiyat verisinden mum grafiği

Kullanım: python kodlar/09-grafik/grafik_mum.py [dosya]
  dosya: varsayılan (boş)
Kurulum: pip install plotly pandas numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import numpy as np, pandas as pd, plotly.graph_objects as go
dosya = A(1, "")  # tarih,acilis,yuksek,dusuk,kapanis sütunlu CSV
if dosya: d = pd.read_csv(dosya)
else: k = 100 + np.random.default_rng(1).normal(0, 1, 60).cumsum(); a = np.r_[100, k[:-1]]; d = pd.DataFrame({"tarih": pd.date_range("2025-01-01", periods=60), "acilis": a, "kapanis": k, "yuksek": np.maximum(a, k) + .6, "dusuk": np.minimum(a, k) - .6})
go.Figure(go.Candlestick(x=d.tarih, open=d.acilis, high=d.yuksek, low=d.dusuk, close=d.kapanis)).write_html("cikti/mum.html", include_plotlyjs="cdn")
