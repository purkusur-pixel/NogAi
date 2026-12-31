"""Excel'i bir sütuna göre sayfalara ayırır

Kullanım: python kodlar/11-veri/veri_excel_bol.py [dosya] [sutun]
  dosya: varsayılan ornek/satis1.xlsx
  sutun: varsayılan sehir
Kurulum: pip install pandas openpyxl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
dosya = A(1, "ornek/satis1.xlsx"); sutun = A(2, "sehir")
with pd.ExcelWriter("cikti/bolunmus.xlsx") as w:
    for ad, g in pd.read_excel(dosya).groupby(sutun): g.to_excel(w, sheet_name=str(ad)[:31], index=False)
