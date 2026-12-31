"""Kullanılmayan kodu bulur

Kullanım: python kodlar/30-kod/kod_olu_bul.py
Kurulum: pip install vulture
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import subprocess
print(subprocess.run([sys.executable, "-m", "vulture", A(1, "ornek/kod.py"), "--min-confidence", A(2, "60")], capture_output=True, text=True).stdout or "Kullanılmayan kod yok")
