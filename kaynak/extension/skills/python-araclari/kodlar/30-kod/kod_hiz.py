"""Kodun yavaş yerlerini bulur

Kullanım: python kodlar/30-kod/kod_hiz.py [dosya]
  dosya: varsayılan ornek/kod.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import cProfile, pstats, runpy
dosya = A(1, "ornek/kod.py"); p = cProfile.Profile(); p.runcall(runpy.run_path, dosya, run_name="__main__"); pstats.Stats(p).sort_stats("cumtime").print_stats(8)
