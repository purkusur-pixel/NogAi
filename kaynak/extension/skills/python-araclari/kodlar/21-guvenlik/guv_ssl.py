"""Site sertifikasının bitiş tarihini söyler

Kullanım: python kodlar/21-guvenlik/guv_ssl.py
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import socket, ssl, time
for s in A(1, "example.com").split(","):
    with ssl.create_default_context().wrap_socket(socket.create_connection((s, 443), 10), server_hostname=s) as b: print(s, int((ssl.cert_time_to_seconds(b.getpeercert()["notAfter"]) - time.time()) / 86400), "gün kaldı")
