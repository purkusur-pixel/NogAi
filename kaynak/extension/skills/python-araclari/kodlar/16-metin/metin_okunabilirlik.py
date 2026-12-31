"""Türkçe okunabilirlik puanı (Ateşman)

Kullanım: python kodlar/16-metin/metin_okunabilirlik.py [dosya]
  dosya: varsayılan ornek/metin.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
dosya = A(1, "ornek/metin.txt"); m = open(dosya, encoding="utf-8").read(); k = re.findall(r"\w+", m); h = len(re.findall(r"[aeıioöuüâîûAEIİOÖUÜ]", m)); c = max(len(re.findall(r"[.!?]+(?:\s|$)", m)), 1); p = 198.825 - 40.175 * h / len(k) - 2.610 * len(k) / c; print(f"{p:.0f}/100", "çok kolay" if p > 89 else "kolay" if p > 69 else "orta" if p > 49 else "zor")
