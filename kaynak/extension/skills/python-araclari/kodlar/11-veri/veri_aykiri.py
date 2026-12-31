"""Aykırı değerleri bulur (IQR)

Kullanım: python kodlar/11-veri/veri_aykiri.py [dosya] [s]
  dosya: varsayılan ornek/kirli.csv
  s: varsayılan tutar
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
dosya = A(1, "ornek/kirli.csv"); s = A(2, "tutar"); d = pd.read_csv(dosya); a, u = d[s].quantile([.25, .75]); print(d[(d[s] < a - 1.5 * (u - a)) | (d[s] > u + 1.5 * (u - a))])
