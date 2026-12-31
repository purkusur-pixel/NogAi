"""Yeni verinin eskisinden saptığını uyarır

Kullanım: python kodlar/12-makine-ogrenmesi/ml_kayma.py [eski] [yeni]
  eski: varsayılan ornek/satis1.xlsx
  yeni: varsayılan ornek/satis2.xlsx
Kurulum: pip install pandas scipy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from scipy.stats import ks_2samp
eski = A(1, "ornek/satis1.xlsx"); yeni = A(2, "ornek/satis2.xlsx"); a, b = pd.read_excel(eski), pd.read_excel(yeni)
for s in a.select_dtypes("number"): p = ks_2samp(a[s], b[s]).pvalue; print(f"{s:8} p={p:.3f}", "KAYMA VAR" if p < .01 else "normal")
