"""Sitelerin çalışıp çalışmadığını izler

Kullanım: python kodlar/19-web/web_ayakta_mi.py [S] [n]
  S: varsayılan https://example.com
  n: varsayılan 3
Kurulum: pip install httpx
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx, time
S = A(1, "https://example.com").split(","); n = int(A(2, "3"))
for _ in range(n):
    for s in S:
        t = time.time()
        try: k = httpx.get(s, timeout=10, follow_redirects=True).status_code
        except httpx.HTTPError as h: k = type(h).__name__
        print(time.strftime("%H:%M:%S"), s, k, f"{(time.time() - t) * 1000:.0f} ms")
    time.sleep(int(A(3, "5")))
