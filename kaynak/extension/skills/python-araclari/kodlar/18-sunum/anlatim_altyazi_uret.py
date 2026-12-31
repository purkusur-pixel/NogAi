"""Metinden süreye yayılmış SRT altyazı üretir

Kullanım: python kodlar/18-sunum/anlatim_altyazi_uret.py [metin] [sure]
  metin: varsayılan ornek/metin.txt
  sure: varsayılan 30
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import re, textwrap
metin = A(1, "ornek/metin.txt"); sure = float(A(2, "30")); P = [p for c in re.split(r"(?<=[.!?])\s+", open(metin, encoding="utf-8").read()) for p in textwrap.wrap(c, 60)]; T = sum(map(len, P)); t = 0; z = lambda s: f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(s % 1 * 1000):03d}"
with open("cikti/uretilen.srt", "w", encoding="utf-8") as f:
    for i, p in enumerate(P, 1): s = sure * len(p) / T; f.write(f"{i}\n{z(t)} --> {z(t + s)}\n{p}\n\n"); t += s
