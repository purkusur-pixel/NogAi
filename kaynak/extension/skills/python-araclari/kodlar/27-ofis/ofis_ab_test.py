"""A/B testinin sonucunu hesaplar

Kullanım: python kodlar/27-ofis/ofis_ab_test.py
Kurulum: pip install statsmodels
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest
a, n, b, m = (int(A(i, v)) for i, v in enumerate(("120", "2400", "156", "2380"), 1)); p = proportions_ztest([a, b], [n, m])[1]; l, u = confint_proportions_2indep(b, m, a, n); print(f"A %{a / n * 100:.2f}, B %{b / m * 100:.2f}, fark %{l * 100:.2f} ile %{u * 100:.2f} arası, p={p:.3f} ->", "fark anlamlı" if p < .05 else "henüz kesin değil")
