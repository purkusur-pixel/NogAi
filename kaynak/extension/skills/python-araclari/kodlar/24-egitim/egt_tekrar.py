"""Kartları aralıklı tekrarla ne zaman çalışacağını söyler

Kullanım: python kodlar/24-egitim/egt_tekrar.py [kart] [puan]
  kart: varsayılan mitoz
  puan: varsayılan 4
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import json
from datetime import date, timedelta
kayit = "cikti/kartlar.json"; K = json.load(open(kayit)) if os.path.exists(kayit) else {k: {"aralik": 0, "kolay": 2.5, "gun": str(date.today())} for k in ("fotosentez", "mitoz", "osmoz")}; kart = A(1, "mitoz"); puan = int(A(2, "4")); c = K.setdefault(kart, {"aralik": 0, "kolay": 2.5, "gun": ""})
c["kolay"] = max(1.3, c["kolay"] + .1 - (5 - puan) * (.08 + (5 - puan) * .02)); c["aralik"] = 1 if puan < 3 or c["aralik"] == 0 else 6 if c["aralik"] == 1 else round(c["aralik"] * c["kolay"]); c["gun"] = str(date.today() + timedelta(c["aralik"])); json.dump(K, open(kayit, "w"), ensure_ascii=False); print(kart, "->", c["gun"]); print("Bugün çalış:", [k for k, v in K.items() if v["gun"] <= str(date.today())])
