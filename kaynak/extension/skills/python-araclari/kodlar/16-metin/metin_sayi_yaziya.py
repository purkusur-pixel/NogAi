"""Tutarı yazıya çevirir (çek, fatura)

Kullanım: python kodlar/16-metin/metin_sayi_yaziya.py [t]
  t: varsayılan 1250.75
Kurulum: pip install num2words
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from num2words import num2words
t = float(A(1, "1250.75")); l = int(t); k = round((t - l) * 100); print(f"Yalnız {num2words(l, lang='tr')} TL" + (f" {num2words(k, lang='tr')} kuruş" if k else ""))
