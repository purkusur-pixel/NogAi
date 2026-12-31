""""Fiyatı artırırsam?" sorusunu senaryolarla hesaplar

Kullanım: python kodlar/23-simulasyon/sim_ya_olursa.py
Kurulum: pip install numpy pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import numpy as np, pandas as pd
fiyat, adet, maliyet, esneklik = (float(A(i, v)) for i, v in enumerate(("100", "1000", "60", "-1.4"), 1)); r = np.random.default_rng(0); e = r.normal(esneklik, .4, 20000); S = []
for z in (-10, 0, 10, 20, 30): a = adet * (1 + z / 100) ** e; k = a * (fiyat * (1 + z / 100) - maliyet); S.append([f"%{z:+d}", a.mean(), k.mean(), np.quantile(k, .05), np.quantile(k, .95), (k > adet * (fiyat - maliyet)).mean() * 100])
print(pd.DataFrame(S, columns=["Zam", "Satış", "Kâr", "Kötü", "İyi", "Artma ihtimali %"]).round(0).to_string(index=False))
