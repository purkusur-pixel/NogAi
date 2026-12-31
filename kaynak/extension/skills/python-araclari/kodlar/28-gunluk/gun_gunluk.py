"""Parolalı günlük tutar

Kullanım: python kodlar/28-gunluk/gun_gunluk.py [yazi]
  yazi: varsayılan Bugün güzel bir gündü.
Kurulum: pip install cryptography
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import base64, json, secrets, time
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
yazi = A(1, "Bugün güzel bir gündü."); f = "cikti/gunluk.gizli"; p = os.getenv("GUNLUK_PAROLA") or ("deneme" if len(sys.argv) < 2 else __import__("getpass").getpass("Parola: ")); v = open(f, "rb").read() if os.path.exists(f) else b""; t = v[:16] or secrets.token_bytes(16); k = Fernet(base64.urlsafe_b64encode(Scrypt(salt=t, length=32, n=2 ** 15, r=8, p=1).derive(p.encode())))
try: G = json.loads(k.decrypt(v[16:])) if v else []
except InvalidToken: raise SystemExit("Parola yanlış")
G.append([time.strftime("%Y-%m-%d %H:%M"), yazi]); open(f, "wb").write(t + k.encrypt(json.dumps(G).encode())); print(*[" | ".join(g) for g in G[-3:]], sep="\n")
