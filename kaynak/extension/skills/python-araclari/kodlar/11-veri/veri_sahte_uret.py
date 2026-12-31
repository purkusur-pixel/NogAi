"""Türkçe sahte test verisi üretir

Kullanım: python kodlar/11-veri/veri_sahte_uret.py [n]
  n: varsayılan 20
Kurulum: pip install faker pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
from faker import Faker
n = int(A(1, "20")); f = Faker("tr_TR"); f.seed_instance(1); d = pd.DataFrame([{"ad": f.name(), "sehir": f.city(), "eposta": f.email(domain="example.com"), "dogum": f.date_of_birth(minimum_age=18)} for _ in range(n)]); d.to_csv("cikti/sahte.csv", index=False, encoding="utf-8-sig"); print(d.head())
