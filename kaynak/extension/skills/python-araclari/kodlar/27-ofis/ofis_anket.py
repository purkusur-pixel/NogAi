"""Anket cevaplarını sayar ve çizer

Kullanım: python kodlar/27-ofis/ofis_anket.py [dosya]
  dosya: varsayılan (boş)
Kurulum: pip install pandas matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, pandas as pd
dosya = A(1, ""); d = pd.read_csv(dosya) if dosya else pd.DataFrame({"Memnuniyet": ["Çok iyi", "İyi", "İyi", "Orta", "Kötü", "İyi", "Çok iyi"]})
for s in d: o = d[s].value_counts(normalize=True) * 100; print(s, o.round(0).to_dict()); o.sort_values().plot.barh(title=f"{s} (n={d[s].count()})", xlabel="%"); plt.tight_layout(); plt.savefig(f"cikti/anket_{s}.png"); plt.clf()
