"""Yarışan çubuklar animasyonu

Kullanım: python kodlar/09-grafik/grafik_yarisan.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install matplotlib pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
from matplotlib.animation import FFMpegWriter, FuncAnimation
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya).pivot_table(index="tarih", columns="urun", values="tutar", aggfunc="sum").fillna(0).cumsum().iloc[::5]; f, a = plt.subplots(figsize=(8, 4.5)); R = {u: f"C{i}" for i, u in enumerate(d)}
def ciz(i): a.clear(); s = d.iloc[i].sort_values(); a.barh(s.index, s, color=[R[u] for u in s.index]); a.set_title(d.index[i])
FuncAnimation(f, ciz, len(d)).save("cikti/yaris.mp4", FFMpegWriter(8))
