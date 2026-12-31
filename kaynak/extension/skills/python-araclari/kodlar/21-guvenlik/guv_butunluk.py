"""Dosyaların değişip değişmediğini denetler

Kullanım: python kodlar/21-guvenlik/guv_butunluk.py [klasor] [kayit]
  klasor: varsayılan ornek
  kayit: varsayılan cikti/ozetler.json
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import hashlib, json
klasor = A(1, "ornek"); kayit = A(2, "cikti/ozetler.json"); Y = {p: hashlib.file_digest(open(p, "rb"), "sha256").hexdigest() for k, _, f in os.walk(klasor) for d in f for p in [os.path.join(k, d)]}
if os.path.exists(kayit): E = json.load(open(kayit)); print("Değişen:", [p for p in Y if p in E and E[p] != Y[p]], "Yeni:", [p for p in Y if p not in E], "Silinen:", [p for p in E if p not in Y])
else: json.dump(Y, open(kayit, "w")); print(len(Y), "dosyanın özeti kaydedildi")
