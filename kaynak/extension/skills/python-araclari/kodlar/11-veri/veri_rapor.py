"""Tabloyu tanıtan HTML raporu üretir

Kullanım: python kodlar/11-veri/veri_rapor.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya); s = pd.DataFrame({"tip": d.dtypes.astype(str), "boş": d.isna().sum(), "farklı": d.nunique(), "örnek": d.iloc[0]})
open("cikti/veri_raporu.html", "w", encoding="utf-8").write(f'<!doctype html><meta charset="utf-8"><style>body{{font:15px system-ui;margin:30px}}td,th{{border:1px solid #ddd;padding:6px 10px}}table{{border-collapse:collapse;margin:16px 0}}</style><h1>{os.path.basename(dosya)}</h1><p>{len(d)} satır, {d.shape[1]} sütun</p>{s.to_html()}{d.describe().round(1).to_html()}{d.select_dtypes("number").corr().round(2).to_html()}')
