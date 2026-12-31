"""Türkçeye uygun büyük/küçük harf çevirir

Kullanım: python kodlar/16-metin/metin_buyuk_kucuk.py [m]
  m: varsayılan istanbul ılık bir şehir
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

m = A(1, "istanbul ılık bir şehir"); b = m.replace("i", "İ").replace("ı", "I").upper(); print(b); print(b.replace("I", "ı").replace("İ", "i").lower()); print(" ".join(k[0].replace("i", "İ").replace("ı", "I").upper() + k[1:] for k in m.split()))
