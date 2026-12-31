"""Yolculuğun yakıt masrafı

Kullanım: python kodlar/28-gunluk/gun_yakit.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

km, l, f, k = (float(A(i, v)) for i, v in enumerate(("450", "6.5", "50", "1"), 1)); m = km * l / 100 * f; print(f"{km * l / 100:.1f} litre, {m:.2f} TL, kişi başı {m / k:.2f} TL (3. parametreye güncel litre fiyatını yazın)")
