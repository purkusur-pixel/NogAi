"""Yeni ve değişen dosyaları hedefe kopyalar (silmez)

Kullanım: python kodlar/20-dosya/dosya_esitle.py [kaynak] [hedef]
  kaynak: varsayılan ornek
  hedef: varsayılan cikti/esit
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import shutil
kaynak = A(1, "ornek"); hedef = A(2, "cikti/esit"); n = 0
for k, _, f in os.walk(kaynak):
    h = os.path.join(hedef, os.path.relpath(k, kaynak)); os.makedirs(h, exist_ok=True)
    for d in f:
        a, b = os.path.join(k, d), os.path.join(h, d)
        if not os.path.exists(b) or os.path.getmtime(a) - os.path.getmtime(b) > 1 or os.path.getsize(a) != os.path.getsize(b): shutil.copy2(a, b); n += 1
print(n, "dosya güncellendi")
