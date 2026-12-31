"""Yazım farkı olan kayıtları eşler

Kullanım: python kodlar/11-veri/veri_benzer_eslestir.py [A1] [B1]
  A1: varsayılan Ahmet Yılmaz,Ayşe Demir,Ofis Kırtasiye Ltd
  B1: varsayılan ahmet yilmaz,Ayse Demır,Ofis Kirtasiye Limited,Can Kaya
Kurulum: pip install rapidfuzz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from rapidfuzz import fuzz, process
A1 = A(1, "Ahmet Yılmaz,Ayşe Demir,Ofis Kırtasiye Ltd").split(","); B1 = A(2, "ahmet yilmaz,Ayse Demır,Ofis Kirtasiye Limited,Can Kaya").split(","); T = str.maketrans("çğıöşüİ", "cgiosui"); n = lambda s: s.translate(T).lower()
for a in A1: b, p, _ = process.extractOne(a, B1, scorer=fuzz.WRatio, processor=n); print(f"{a}  ->  {b}  (%{p:.0f})")
