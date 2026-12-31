"""İki yazarın üslubunu sayılarla karşılaştırır

Kullanım: python kodlar/16-metin/metin_uslup.py [bir] [iki]
  bir: varsayılan ornek/metin.txt
  iki: varsayılan ornek/diyalog.txt
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd, re
def o(p): m = open(p, encoding="utf-8").read(); k = re.findall(r"\w+", m.lower()); c = [x for x in re.split(r"[.!?]+\s", m) if x.strip()]; return {"cümle uzunluğu": len(k) / len(c), "kelime uzunluğu": sum(map(len, k)) / len(k), "söz varlığı %": 100 * len(set(k)) / len(k), "virgül/cümle": m.count(",") / len(c)}
bir = A(1, "ornek/metin.txt"); iki = A(2, "ornek/diyalog.txt"); print(pd.DataFrame({bir: o(bir), iki: o(iki)}).round(2))
