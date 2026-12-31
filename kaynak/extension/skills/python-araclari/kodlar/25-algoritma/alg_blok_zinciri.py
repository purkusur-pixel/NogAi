"""Mini blok zinciri, değişikliği yakalar

Kullanım: python kodlar/25-algoritma/alg_blok_zinciri.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import hashlib, json
o = lambda b: hashlib.sha256(json.dumps({k: v for k, v in b.items() if k != "ozet"}, sort_keys=True).encode()).hexdigest(); Z = []
for v in A(1, "Ali->Ece 10,Ece->Can 5").split(","):
    b = {"no": len(Z), "veri": v, "onceki": Z[-1]["ozet"] if Z else "0", "sayac": 0}
    while not o(b).startswith("000"): b["sayac"] += 1
    b["ozet"] = o(b); Z.append(b); print(b["no"], v, b["ozet"][:16])
dogru = lambda: all(b["ozet"] == o(b) and (i == 0 or b["onceki"] == Z[i - 1]["ozet"]) for i, b in enumerate(Z)); print("Geçerli:", dogru()); Z[0]["veri"] = "Ali->Ece 1000"; print("Oynanınca:", dogru())
