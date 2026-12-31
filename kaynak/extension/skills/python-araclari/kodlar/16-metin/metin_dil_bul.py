"""Metnin dilini algılar

Kullanım: python kodlar/16-metin/metin_dil_bul.py
Kurulum: pip install langdetect
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from langdetect import DetectorFactory, detect_langs
DetectorFactory.seed = 0; print(detect_langs(A(1, "Bugün hava çok güzel, dışarı çıkalım mı?")))
