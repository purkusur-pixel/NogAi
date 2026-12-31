"""Kişi ve yer adı adaylarını bulur

Kullanım: python kodlar/16-metin/metin_ozel_ad.py [dosya]
  dosya: varsayılan ornek/metin.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
from collections import Counter
dosya = A(1, "ornek/metin.txt"); m = open(dosya, encoding="utf-8").read(); print(Counter(re.sub(r"['’].*", "", a) for a in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]+(?:['’]\w+)?(?:\s[A-ZÇĞİÖŞÜ][a-zçğıöşü]+)*", m)).most_common(10))
