"""Türkçe kelimeyi hecelerine ayırır

Kullanım: python kodlar/16-metin/metin_hecele.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
print(*["-".join(re.findall(r"[^aeıioöuü]*?[aeıioöuüâîû](?:[^aeıioöuüâîû]+(?![aeıioöuüâîû]))?(?=[^aeıioöuüâîû]?[aeıioöuüâîû]|$)", k)) or k for k in A(1, "merhaba öğretmenler türkçe araba").lower().split()], sep="\n")
