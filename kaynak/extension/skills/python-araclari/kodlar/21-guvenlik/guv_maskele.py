"""Metindeki TC no, kart, telefon ve e-postayı maskeler

Kullanım: python kodlar/21-guvenlik/guv_maskele.py [girdi]
  girdi: varsayılan TC 10000000146, kart 4111 1111 1111 1111, tel 0555 111 22 33, ornek@example.com
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
girdi = A(1, "TC 10000000146, kart 4111 1111 1111 1111, tel 0555 111 22 33, ornek@example.com"); m = open(girdi, encoding="utf-8").read() if os.path.exists(girdi) else girdi
def tc(x): d = list(map(int, x)); return (sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10 == d[9] and sum(d[:10]) % 10 == d[10]
def luhn(x): return sum(sum(divmod(int(c) * (1 + i % 2), 10)) for i, c in enumerate(reversed(re.sub(r"\D", "", x)))) % 10 == 0
m = re.sub(r"\b(?:\d[ -]?){15,16}\b", lambda e: "[KART]" + (" " if e[0].endswith(" ") else "") if luhn(e[0]) else e[0], m); m = re.sub(r"\b[1-9]\d{10}\b", lambda e: "[TC]" if tc(e[0]) else e[0], m); m = re.sub(r"(?:\+90 ?|\b0)5\d{2} ?\d{3} ?\d{2} ?\d{2}\b", "[TELEFON]", m); print(re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[E-POSTA]", m))
