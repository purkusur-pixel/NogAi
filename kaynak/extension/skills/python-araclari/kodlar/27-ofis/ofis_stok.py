"""Azalan stokları uyarır, sipariş önerir

Kullanım: python kodlar/27-ofis/ofis_stok.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

S = [s.split(":") for s in A(1, "Defter:12:30:5,Kalem:200:50:10,Silgi:8:20:2").split(",")]  # ad:stok:en az:günlük satış
for a, s, e, g in S: s, e, g = int(s), int(e), float(g); print(f"{a}: {s / g:.0f} günlük stok", f"-> SİPARİŞ VER ({max(int(g * 30 - s), 0)} adet)" if s <= e else "")
