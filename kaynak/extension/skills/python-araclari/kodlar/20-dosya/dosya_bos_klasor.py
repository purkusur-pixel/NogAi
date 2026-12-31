"""Boş klasörleri listeler, istenirse siler

Kullanım: python kodlar/20-dosya/dosya_bos_klasor.py [klasor] [sil]
  klasor: varsayılan cikti
  sil: varsayılan goster
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

klasor = A(1, "cikti"); sil = A(2, "goster") == "sil"
for k, _, _ in os.walk(klasor, topdown=False):
    if not os.listdir(k) and k != klasor: print("Boş:", k); sil and os.rmdir(k)
