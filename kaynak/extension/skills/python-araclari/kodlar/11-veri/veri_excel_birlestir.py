"""Birden çok Excel'i tek dosyada toplar

Kullanım: python kodlar/11-veri/veri_excel_birlestir.py [desen]
  desen: varsayılan ornek/satis?.xlsx
Kurulum: pip install pandas openpyxl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob, pandas as pd
desen = A(1, "ornek/satis?.xlsx"); d = pd.concat([pd.read_excel(p).assign(kaynak=os.path.basename(p)) for p in sorted(glob.glob(desen))]); d.to_excel("cikti/birlesik.xlsx", index=False); print(len(d), "satır")
