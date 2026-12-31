"""Dosyayı dijital imzalar ve doğrular

Kullanım: python kodlar/21-guvenlik/guv_imza.py [dosya]
  dosya: varsayılan ornek/metin.txt
Kurulum: pip install cryptography
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
dosya = A(1, "ornek/metin.txt"); v = open(dosya, "rb").read(); k = Ed25519PrivateKey.generate(); i = k.sign(v); k.public_key().verify(i, v); print("İmza geçerli:", i.hex()[:32], "...")
try: k.public_key().verify(i, v + b"x")
except InvalidSignature: print("Değiştirilmiş dosya yakalandı")
