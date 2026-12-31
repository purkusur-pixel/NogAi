"""Dört grafiklik özet pano

Kullanım: python kodlar/09-grafik/grafik_pano.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya, parse_dates=["tarih"]); f, a = plt.subplots(2, 2, figsize=(13, 8)); d.groupby(d.tarih.dt.to_period("M"))["tutar"].sum().plot.bar(ax=a[0, 0], title="Aylık", rot=0, xlabel=""); d.groupby("urun")["tutar"].sum().sort_values().plot.barh(ax=a[0, 1], title="Ürün", ylabel=""); d.groupby("sehir")["tutar"].sum().plot.pie(ax=a[1, 0], title="Şehir", ylabel="", autopct="%%%.0f"); d["tutar"].plot.hist(ax=a[1, 1], bins=20, title="Dağılım", ylabel="Adet"); f.tight_layout(); f.savefig("cikti/pano.png", dpi=130)
