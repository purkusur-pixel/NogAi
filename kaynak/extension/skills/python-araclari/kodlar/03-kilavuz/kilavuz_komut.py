"""Bir komut satırı programının yardımından kılavuz çıkarır

Kullanım: python kodlar/03-kilavuz/kilavuz_komut.py [komut]
  komut: varsayılan python3 -m zipfile
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import subprocess
komut = A(1, "python3 -m zipfile"); c = subprocess.run(komut.split() + ["--help"], capture_output=True, text=True)
open("cikti/komut_kilavuzu.md", "w", encoding="utf-8").write(f"# {komut} kullanımı\n\n```\n{(c.stdout or c.stderr).strip()}\n```\n")
