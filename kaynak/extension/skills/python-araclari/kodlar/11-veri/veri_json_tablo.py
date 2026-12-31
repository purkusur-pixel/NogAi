"""İç içe JSON'u düz tabloya çevirir

Kullanım: python kodlar/11-veri/veri_json_tablo.py [dosya] [yol]
  dosya: varsayılan ornek/veri.json
  yol: varsayılan siparisler
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import json, pandas as pd
dosya = A(1, "ornek/veri.json"); yol = A(2, "siparisler"); d = pd.json_normalize(json.load(open(dosya, encoding="utf-8")), yol); d.to_csv("cikti/json_tablo.csv", index=False); print(d)
