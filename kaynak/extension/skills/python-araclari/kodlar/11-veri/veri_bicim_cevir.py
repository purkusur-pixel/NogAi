"""CSV, Excel, JSON ve Parquet arasında çevirir

Kullanım: python kodlar/11-veri/veri_bicim_cevir.py [giris] [cikis]
  giris: varsayılan ornek/satis.csv
  cikis: varsayılan cikti/satis.json
Kurulum: pip install pandas openpyxl pyarrow
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
giris = A(1, "ornek/satis.csv"); cikis = A(2, "cikti/satis.json"); u = lambda p: p.rsplit(".", 1)[1]
d = {"csv": pd.read_csv, "xlsx": pd.read_excel, "json": pd.read_json, "parquet": pd.read_parquet}[u(giris)](giris)
{"csv": lambda: d.to_csv(cikis, index=False), "xlsx": lambda: d.to_excel(cikis, index=False), "json": lambda: d.to_json(cikis, orient="records", force_ascii=False, indent=1), "parquet": lambda: d.to_parquet(cikis)}[u(cikis)]()
