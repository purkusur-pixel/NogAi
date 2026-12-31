"""Kredili not ortalaması hesaplar

Kullanım: python kodlar/24-egitim/egt_ortalama.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

D = [d.split(":") for d in A(1, "Matematik:4:85;Tarih:2:70;Fizik:3:92").split(";")]; t = sum(int(k) for _, k, _ in D); print(f"Ağırlıklı ortalama: {sum(int(k) * float(n) for _, k, n in D) / t:.2f} ({t} kredi)")
