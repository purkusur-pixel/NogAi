"""Yazdıkça sonraki kelimeyi önerir

Kullanım: python kodlar/14-kucuk-ai/ai_sonraki_kelime.py [dosya] [on]
  dosya: varsayılan ornek/metin.txt
  on: varsayılan en
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from collections import Counter
dosya = A(1, "ornek/metin.txt"); on = A(2, "en"); k = open(dosya, encoding="utf-8").read().lower().split(); print([w for w, _ in Counter(b for a, b in zip(k, k[1:]) if a == on.lower()).most_common(5)])
