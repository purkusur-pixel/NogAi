"""IBAN'ı doğrular

Kullanım: python kodlar/26-harita-tarih/para_iban.py [i]
  i: varsayılan TR33 0006 1005 1978 6457 8413 26
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

i = A(1, "TR33 0006 1005 1978 6457 8413 26").replace(" ", "").upper(); g = i.isalnum() and (len(i) == 26 or not i.startswith("TR")) and int("".join(str(int(c, 36)) for c in i[4:] + i[:4])) % 97 == 1; print(i, "biçimi GEÇERLİ (hesabın varlığını göstermez)" if g else "GEÇERSİZ")
