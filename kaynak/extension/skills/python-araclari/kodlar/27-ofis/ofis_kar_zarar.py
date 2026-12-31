"""Aylık gelir-gider tablosu

Kullanım: python kodlar/27-ofis/ofis_kar_zarar.py [dosya] [oran]
  dosya: varsayılan ornek/satis.csv
  oran: varsayılan 0.6
Kurulum: pip install pandas openpyxl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
dosya = A(1, "ornek/satis.csv"); oran = float(A(2, "0.6")); d = pd.read_csv(dosya, parse_dates=["tarih"]); t = d.groupby(d.tarih.dt.strftime("%Y-%m")).tutar.sum().to_frame("Gelir"); t["Gider"] = t.Gelir * oran + 2000; t["Kâr"] = t.Gelir - t.Gider; t["Marj %"] = t["Kâr"] / t.Gelir * 100; t.round(1).to_excel("cikti/kar_zarar.xlsx"); print(t.round(1))
