"""Müşterileri değerine göre sınıflar (RFM)

Kullanım: python kodlar/27-ofis/ofis_musteri_puan.py [dosya]
  dosya: varsayılan (boş)
Kurulum: pip install pandas numpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np, pandas as pd
dosya = A(1, ""); r = np.random.default_rng(0); d = pd.read_csv(dosya, parse_dates=["tarih"]) if dosya else pd.DataFrame({"musteri": r.integers(1, 40, 300), "tarih": pd.Timestamp("2025-01-01") + pd.to_timedelta(r.integers(0, 365, 300), "D"), "tutar": r.gamma(2, 200, 300)})
t = d.groupby("musteri").agg(yenilik=("tarih", lambda s: (d.tarih.max() - s.max()).days), siklik=("tarih", "size"), tutar=("tutar", "sum")); p = lambda s, ters=False: pd.qcut(s.rank(method="first", ascending=not ters), 4, labels=False) + 1; t["puan"] = p(t.yenilik, True) + p(t.siklik) + p(t.tutar); t["sinif"] = pd.cut(t.puan, [0, 5, 9, 12], labels=["Riskli", "Orta", "Değerli"]); print(t.sort_values("puan", ascending=False).head(5).round(0)); print(t.sinif.value_counts().to_dict())
