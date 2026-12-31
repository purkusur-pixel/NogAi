"""PSD katmanlarını yeri, saydamlığı ve görünürlüğüyle listeler

Kullanım: python kodlar/31-secim-duzenleme/psd_liste.py [dosya]
  dosya: varsayılan ornek/katmanli.psd
Kurulum: pip install psd-tools
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from psd_tools import PSDImage
dosya = A(1, "ornek/katmanli.psd"); p = PSDImage.open(dosya); print(p.size)
def yaz(g, n=0):
    for l in reversed(g): print("  " * n + ("● " if l.visible else "○ ") + l.name, l.kind, f"yer={l.offset} boyut={l.size} saydamlık=%{l.opacity * 100 // 255}"); l.is_group() and yaz(l, n + 1)
yaz(p)
