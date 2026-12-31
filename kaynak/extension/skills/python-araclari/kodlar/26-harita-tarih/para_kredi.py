"""Kredi taksiti ve ödeme planı

Kullanım: python kodlar/26-harita-tarih/para_kredi.py [ay]
  ay: varsayılan 100000
Kurulum: pip install pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
tutar, faiz, ay = float(A(1, "100000")), float(A(2, "3.5")) / 100, int(A(3, "12")); vergi = 1 + float(A(4, "0")) / 100; f = faiz * vergi; t = tutar * f / (1 - (1 + f) ** -ay) if f else tutar / ay; k = tutar; P = []
for i in range(1, ay + 1): z = k * f; k -= t - z; P.append([i, t, t - z, z, max(k, 0)])
d = pd.DataFrame(P, columns=["Ay", "Taksit", "Anapara", "Faiz", "Kalan"]).round(2); d.to_csv("cikti/kredi.csv", index=False); print(d.head(3).to_string(index=False)); print(f"Toplam ödeme: {t * ay:,.2f} (4. parametre: faize eklenen vergi oranı %)")
