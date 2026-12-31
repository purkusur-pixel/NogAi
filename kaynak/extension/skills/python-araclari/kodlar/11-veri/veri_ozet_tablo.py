"""Özet (pivot) tablo ve toplamlar

Kullanım: python kodlar/11-veri/veri_ozet_tablo.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas openpyxl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
dosya = A(1, "ornek/satis.csv"); t = pd.read_csv(dosya).pivot_table(index="urun", columns="sehir", values="tutar", aggfunc="sum", margins=True, margins_name="Toplam"); t.to_excel("cikti/ozet.xlsx"); print(t)
