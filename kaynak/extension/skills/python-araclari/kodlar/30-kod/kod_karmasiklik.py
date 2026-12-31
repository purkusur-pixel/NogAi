"""Karmaşık fonksiyonları listeler

Kullanım: python kodlar/30-kod/kod_karmasiklik.py
Kurulum: pip install radon
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from radon.complexity import cc_rank, cc_visit
for f in sorted(cc_visit(open(A(1, "ornek/kod.py"), encoding="utf-8").read()), key=lambda f: -f.complexity): print(cc_rank(f.complexity), f.complexity, f.name)
