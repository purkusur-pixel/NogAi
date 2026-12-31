"""Cevaptaki cümlelerin kaynakta geçip geçmediğini ölçer

Kullanım: python kodlar/15-dil-modeli/llm_kaynak_denetle.py [kaynak] [cevap]
  kaynak: varsayılan ornek/metin.txt
  cevap: varsayılan Ankara ülkenin başkentidir. Ankara denize kıyısı olan bir şehirdir.
Kurulum: pip install rapidfuzz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
from rapidfuzz import fuzz
kaynak = A(1, "ornek/metin.txt"); cevap = A(2, "Ankara ülkenin başkentidir. Ankara denize kıyısı olan bir şehirdir."); K = re.split(r"(?<=[.!?])\s+", open(kaynak, encoding="utf-8").read())
for c in re.split(r"(?<=[.!?])\s+", cevap): p, k = max((fuzz.token_set_ratio(c, k), k) for k in K); print("DESTEKLİ " if p > 75 else "KONTROL ET", f"{p:.0f}", c)
