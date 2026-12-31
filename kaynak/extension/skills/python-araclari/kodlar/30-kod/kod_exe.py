"""Python programını tek EXE dosyası yapar

Kullanım: python kodlar/30-kod/kod_exe.py
Kurulum: pip install pyinstaller
Gerekir: PyInstaller
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import subprocess
subprocess.run([sys.executable, "-m", "PyInstaller", "--onefile", "--distpath", "cikti", "--workpath", "cikti/_b", "--specpath", "cikti/_b", A(1, "ornek/kod.py")], check=True)
