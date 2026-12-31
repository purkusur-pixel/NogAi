"""Log dosyasındaki hataları özetler

Kullanım: python kodlar/20-dosya/dosya_log_incele.py [dosya]
  dosya: varsayılan ornek/uygulama.log
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
from collections import Counter
dosya = A(1, "ornek/uygulama.log"); S = open(dosya, encoding="utf-8", errors="replace").read().splitlines(); print(Counter(m[0] for s in S if (m := re.search(r"INFO|WARNING|ERROR|CRITICAL", s)))); print("En çok hata veren:", Counter(m[1] for s in S if (m := re.search(r"ERROR (\w+)", s))).most_common(3))
