"""Güçlü parola ve akılda kalır parola cümlesi üretir

Kullanım: python kodlar/21-guvenlik/guv_parola.py [n]
  n: varsayılan 18
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import secrets, string
n = int(A(1, "18")); c = string.ascii_letters + string.digits + "!@#%+-_?"; print("".join(secrets.choice(c) for _ in range(n))); K = "bulut masa kedi orman tuz lamba nehir kiraz vapur halı çakıl rüzgar tepsi ceviz fener gömlek saksı deniz kum yaprak".split(); print("-".join(secrets.choice(K) for _ in range(6)), "(listeyi büyütün, kısa liste zayıftır)")
