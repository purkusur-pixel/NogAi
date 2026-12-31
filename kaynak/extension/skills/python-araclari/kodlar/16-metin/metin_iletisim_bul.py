"""Metinden e-posta, telefon ve bağlantı ayıklar

Kullanım: python kodlar/16-metin/metin_iletisim_bul.py [dosya]
  dosya: varsayılan ornek/metin.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
dosya = A(1, "ornek/metin.txt"); m = open(dosya, encoding="utf-8").read()
for ad, d in {"E-posta": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "Telefon": r"(?:\+90[ ]?|0)\(?5?\d{2,3}\)?[ ]?\d{3}[ ]?\d{2}[ ]?\d{2}", "Bağlantı": r"https?://\S+"}.items(): print(ad, re.findall(d, m))
