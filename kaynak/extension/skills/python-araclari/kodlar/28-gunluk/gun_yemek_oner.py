"""Eldeki malzemeyle yapılabilecek yemekler

Kullanım: python kodlar/28-gunluk/gun_yemek_oner.py [e]
  e: varsayılan yumurta,domates,biber,makarna
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

T = {"Menemen": "yumurta domates biber", "Omlet": "yumurta süt", "Mercimek çorbası": "mercimek soğan havuç", "Cacık": "yoğurt salatalık sarımsak", "Domatesli makarna": "makarna domates sarımsak"}; e = set(A(1, "yumurta,domates,biber,makarna").split(","))
for y, m in sorted(T.items(), key=lambda t: len(set(t[1].split()) - e)): k = set(m.split()) - e; print(f"{y}:", "hepsi var" if not k else "eksik " + ", ".join(sorted(k)))
