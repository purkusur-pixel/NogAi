"""Dosyayı parolayla şifreler ve çözer

Kullanım: python kodlar/21-guvenlik/guv_sifrele.py [islem] [dosya]
  islem: varsayılan sifrele
  dosya: varsayılan ornek/metin.txt
Kurulum: pip install cryptography
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import base64, secrets
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
islem = A(1, "sifrele"); dosya = A(2, "ornek/metin.txt"); parola = os.getenv("DOSYA_PAROLA") or ("deneme-parolasi" if len(sys.argv) < 2 else __import__("getpass").getpass("Parola: ")); F = lambda t: Fernet(base64.urlsafe_b64encode(Scrypt(salt=t, length=32, n=2 ** 15, r=8, p=1).derive(parola.encode()))); v = open(dosya, "rb").read(); ad = "cikti/" + os.path.basename(dosya)
if islem == "sifrele": t = secrets.token_bytes(16); open(ad + ".gizli", "wb").write(t + F(t).encrypt(v)); print(ad + ".gizli")
else: open(ad.removesuffix(".gizli"), "wb").write(F(v[:16]).decrypt(v[16:])); print("Çözüldü")
