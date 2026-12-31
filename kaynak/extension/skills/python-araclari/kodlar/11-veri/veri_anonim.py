"""Kişisel sütunları geri döndürülemez koda çevirir

Kullanım: python kodlar/11-veri/veri_anonim.py [dosya] [S]
  dosya: varsayılan ornek/film.csv
  S: varsayılan kisi
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import hashlib, hmac, pandas as pd, secrets
dosya = A(1, "ornek/film.csv"); S = A(2, "kisi").split(","); g = secrets.token_bytes(16); d = pd.read_csv(dosya)
for s in S: d[s] = d[s].map(lambda v: hmac.new(g, str(v).encode(), hashlib.sha256).hexdigest()[:10])
d.to_csv("cikti/anonim.csv", index=False); print(d.head(3))
