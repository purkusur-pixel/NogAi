"""Türkçe kelimelerin kökünü yaklaşık bulur

Kullanım: python kodlar/16-metin/metin_kok.py [k]
  k: varsayılan kitaplarımızdan evlerde gözlükçüler okullar
Kurulum: pip install snowballstemmer
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import snowballstemmer
k = A(1, "kitaplarımızdan evlerde gözlükçüler okullar").split(); print(dict(zip(k, snowballstemmer.stemmer("turkish").stemWords(k))))
