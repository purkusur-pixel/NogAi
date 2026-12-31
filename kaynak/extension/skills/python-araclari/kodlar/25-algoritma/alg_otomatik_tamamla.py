"""Harf ağacıyla (trie) otomatik tamamlama

Kullanım: python kodlar/25-algoritma/alg_otomatik_tamamla.py [on]
  on: varsayılan ba
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
kok = {}
for k in re.findall(r"\w+", open(A(1, "ornek/metin.txt"), encoding="utf-8").read().lower()):
    d = kok
    for h in k: d = d.setdefault(h, {})
    d["$"] = k
def topla(d): return ([d["$"]] if "$" in d else []) + [x for h, a in d.items() if h != "$" for x in topla(a)]
on = A(2, "ba"); d = kok
for h in on: d = d.get(h, {})
print(on, "->", topla(d))
