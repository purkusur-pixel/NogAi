"""Kodu biçimler ve düzeltilebilir hataları giderir

Kullanım: python kodlar/30-kod/kod_bicimle.py [dosya]
  dosya: varsayılan ornek/kod.py
Kurulum: pip install ruff
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import shutil, subprocess
dosya = A(1, "ornek/kod.py"); h = "cikti/bicimli.py"; shutil.copy(dosya, h); subprocess.run([sys.executable, "-m", "ruff", "check", "--fix", "--exit-zero", h]); subprocess.run([sys.executable, "-m", "ruff", "format", h], check=True)
