"""Kodda unutulmuş parola ve anahtarları bulur

Kullanım: python kodlar/21-guvenlik/guv_anahtar_ara.py [klasor]
  klasor: varsayılan ornek
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
klasor = A(1, "ornek"); D = dict([("API anahtarı", r"(?i)(?:api[_-]?key|secret|token)\s*[=:]\s*['\"][\w\-]{16,}"), ("Parola", r"(?i)(?:password|parola|sifre)\s*[=:]\s*['\"][^'\"]{4,}"), ("AWS", r"AKIA[0-9A-Z]{16}"), ("Özel anahtar", r"-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}")]); n = 0
for k, dz, f in os.walk(klasor):
    dz[:] = [d for d in dz if d not in (".git", "node_modules", ".venv")]
    for d in f:
        p = os.path.join(k, d)
        if os.path.getsize(p) > 2e6: continue
        for i, s in enumerate(open(p, encoding="utf-8", errors="ignore"), 1):
            for ad, r in D.items():
                if re.search(r, s): n += 1; print(f"{p}:{i} {ad}")
print("Bulgu:", n)
