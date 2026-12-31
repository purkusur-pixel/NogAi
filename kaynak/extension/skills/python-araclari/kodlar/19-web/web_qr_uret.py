"""QR kod üretir (bağlantı, Wi-Fi)

Kullanım: python kodlar/19-web/web_qr_uret.py [metin]
  metin: varsayılan https://example.com
Kurulum: pip install segno
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import segno
metin = A(1, "https://example.com"); q = segno.make(metin, error="h"); q.save("cikti/qr.png", scale=10); q.save("cikti/qr.svg")
