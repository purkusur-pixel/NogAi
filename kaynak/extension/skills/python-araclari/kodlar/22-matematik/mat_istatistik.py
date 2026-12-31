"""İki grubun farkı anlamlı mı test eder

Kullanım: python kodlar/22-matematik/mat_istatistik.py [dosya] [grup] [deger]
  dosya: varsayılan ornek/satis.csv
  grup: varsayılan sehir
  deger: varsayılan tutar
Kurulum: pip install pandas scipy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from scipy import stats
dosya = A(1, "ornek/satis.csv"); grup = A(2, "sehir"); deger = A(3, "tutar"); d = pd.read_csv(dosya); a, b = [g[deger] for _, g in d.groupby(grup)][:2]; t = stats.ttest_ind(a, b, equal_var=False); u = stats.mannwhitneyu(a, b); print(f"Ortalamalar: {a.mean():.0f} / {b.mean():.0f}\nWelch t: p={t.pvalue:.3f}\nMann-Whitney: p={u.pvalue:.3f}\nSonuç:", "fark anlamlı" if t.pvalue < .05 else "anlamlı fark bulunamadı")
