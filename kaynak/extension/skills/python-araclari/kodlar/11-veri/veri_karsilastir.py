"""İki tablonun eklenen, silinen ve değişen satırlarını bulur

Kullanım: python kodlar/11-veri/veri_karsilastir.py [eski] [yeni] [anahtar]
  eski: varsayılan (boş)
  yeni: varsayılan (boş)
  anahtar: varsayılan id
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
eski = A(1, ""); yeni = A(2, ""); anahtar = A(3, "id"); e = pd.read_csv(eski) if eski else pd.DataFrame({"id": [1, 2, 3], "fiyat": [10, 20, 30]}); y = pd.read_csv(yeni) if yeni else pd.DataFrame({"id": [2, 3, 4], "fiyat": [20, 35, 40]})
m = e.merge(y, on=anahtar, how="outer", suffixes=("_eski", "_yeni"), indicator="durum"); m["durum"] = m.durum.map({"left_only": "silindi", "right_only": "eklendi", "both": "aynı"}).astype(str)
for s in e.columns.drop(anahtar): m.loc[(m.durum == "aynı") & (m[s + "_eski"] != m[s + "_yeni"]), "durum"] = "değişti"
print(m[m.durum != "aynı"])
