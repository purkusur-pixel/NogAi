"""Eski Türkçe kodlamalı dosyaları UTF-8 yapar

Kullanım: python kodlar/20-dosya/dosya_metin_cevir.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob
for p in glob.glob(A(1, "ornek/*.txt")):
    h = open(p, "rb").read()
    try: h.decode("utf-8"); print(p, "zaten UTF-8")
    except UnicodeDecodeError: open("cikti/utf8_" + os.path.basename(p), "w", encoding="utf-8").write(h.decode("cp1254")); print(p, "çevrildi")
