"""Banka ekstresini harcama türlerine ayırır

Kullanım: python kodlar/26-harita-tarih/para_butce.py [dosya]
  dosya: varsayılan ornek/ekstre.csv
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
dosya = A(1, "ornek/ekstre.csv"); T = {"Market": "MIGROS|BIM|A101|SOK|CARREFOUR", "Ulaşım": "SHELL|OPET|BENZIN|TAKSI|METRO", "Abonelik": "NETFLIX|SPOTIFY|YOUTUBE", "Gelir": "MAAS"}; d = pd.read_csv(dosya); d["tur"] = "Diğer"
for k, r in T.items(): d.loc[d.aciklama.str.contains(r, case=False, regex=True), "tur"] = k
d.to_csv("cikti/butce.csv", index=False, encoding="utf-8-sig"); print(d.groupby("tur").tutar.sum().sort_values())
