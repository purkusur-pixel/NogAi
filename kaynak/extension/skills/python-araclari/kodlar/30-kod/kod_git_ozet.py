"""Git geçmişinden sürüm notu çıkarır

Kullanım: python kodlar/30-kod/kod_git_ozet.py [klasor] [n]
  klasor: varsayılan .
  n: varsayılan 30
Gerekir: Git
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import subprocess
klasor = A(1, "."); n = A(2, "30"); c = subprocess.run(["git", "-C", klasor, "log", f"-{n}", "--pretty=%h|%ad|%s", "--date=short"], capture_output=True, text=True); B = {"Yenilikler": [], "Düzeltmeler": [], "Diğer": []}
for s in c.stdout.splitlines(): h, t, m = s.split("|", 2); B["Yenilikler" if m.lower().startswith(("feat", "ekle", "add")) else "Düzeltmeler" if m.lower().startswith(("fix", "düzelt")) else "Diğer"].append(f"- {m} ({h})")
print("\n\n".join(f"## {k}\n" + "\n".join(v) for k, v in B.items() if v) or "Git geçmişi bulunamadı")
