"""KDV dahil ve hariç tutar hesaplar

Kullanım: python kodlar/26-harita-tarih/para_kdv.py [o]
  o: varsayılan 1000
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from decimal import ROUND_HALF_UP, Decimal as D
t, o = D(A(1, "1000")), D(A(2, "20")) / 100; q = lambda x: x.quantize(D("0.01"), ROUND_HALF_UP); print("Hariçse -> KDV:", q(t * o), "Dahil:", q(t * (1 + o))); print("Dahilse -> Hariç:", q(t / (1 + o)), "KDV:", t - q(t / (1 + o)))
