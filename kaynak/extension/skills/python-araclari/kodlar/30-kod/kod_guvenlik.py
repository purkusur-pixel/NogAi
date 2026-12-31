"""Güvenlik açıklarını tarar

Kullanım: python kodlar/30-kod/kod_guvenlik.py
Kurulum: pip install bandit
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import subprocess
print(subprocess.run([sys.executable, "-m", "bandit", "-q", "-r", A(1, "ornek/kod.py")], capture_output=True, text=True).stdout or "Bulgu yok")
