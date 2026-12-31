"""Kelime, cümle ve okuma süresini hesaplar

Kullanım: python kodlar/16-metin/metin_kelime_say.py [dosya]
  dosya: varsayılan ornek/metin.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
from collections import Counter
dosya = A(1, "ornek/metin.txt"); m = open(dosya, encoding="utf-8").read(); k = re.findall(r"\w+", m.replace("I", "ı").replace("İ", "i").lower()); print(len(k), "kelime,", len(re.findall(r"[.!?]+(?:\s|$)", m)), "cümle,", round(len(k) / 200, 1), "dakika okuma"); print(Counter(w for w in k if len(w) > 3).most_common(8))
