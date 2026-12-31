"""Dosyayı kaldığı yerden devam ederek indirir

Kullanım: python kodlar/19-web/web_indir.py [adres]
  adres: varsayılan https://example.com/index.html
Kurulum: pip install httpx
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import httpx
adres = A(1, "https://example.com/index.html"); yol = "cikti/" + (os.path.basename(adres.split("?")[0]) or "indirilen"); n = os.path.getsize(yol) if os.path.exists(yol) else 0
with httpx.stream("GET", adres, headers={"Range": f"bytes={n}-"} if n else {}, follow_redirects=True) as r:
    if r.status_code == 416: print("Zaten tamam"); raise SystemExit
    r.raise_for_status()
    with open(yol, "ab" if r.status_code == 206 else "wb") as f:
        for p in r.iter_bytes(): f.write(p); print(f"\r{f.tell() / 1e6:.1f} MB", end="")
