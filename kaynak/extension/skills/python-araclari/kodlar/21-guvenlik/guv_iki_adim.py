"""İki adımlı doğrulama kodu üretir (TOTP)

Kullanım: python kodlar/21-guvenlik/guv_iki_adim.py
Kurulum: pip install pyotp
"""
import os, sys


import pyotp
g = os.getenv("TOTP_GIZLI") or pyotp.random_base32(); t = pyotp.TOTP(g); print("Kod:", t.now()); print("Kurulum bağlantısı:", t.provisioning_uri("ornek@example.com", issuer_name="OrnekUygulama")) if not os.getenv("TOTP_GIZLI") else None
