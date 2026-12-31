"""Teklifleri ağırlıklı puanla karşılaştırır

Kullanım: python kodlar/27-ofis/ofis_teklif.py
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
T = pd.DataFrame([t.split(":") for t in A(1, "A Firması:10000:7:4,B Firması:12000:3:5,C Firması:9000:14:3").split(",")], columns=["firma", "fiyat", "gun", "kalite"]).set_index("firma").astype(float); w = [float(x) for x in A(2, "0.5,0.2,0.3").split(",")]; T["puan"] = (w[0] * T.fiyat.min() / T.fiyat + w[1] * T.gun.min() / T.gun + w[2] * T.kalite / 5) * 100; print(T.sort_values("puan", ascending=False).round(1))
