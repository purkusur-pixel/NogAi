"""Kılavuzdaki eksik resim ve boş açıklamaları bulur

Kullanım: python kodlar/03-kilavuz/kilavuz_kontrol.py [dosya]
  dosya: varsayılan ornek/adimlar.json
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import json
dosya = A(1, "ornek/adimlar.json"); sorun = 0
for i, a in enumerate(json.load(open(dosya, encoding="utf-8"))["adimlar"], 1):
    for s in (not os.path.exists(a["resim"]) and "resim yok", len(a["aciklama"]) < 10 and "açıklama kısa"):
        if s: sorun += 1; print(f"Adım {i}: {s}")
print("Sorun sayısı:", sorun)
