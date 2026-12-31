"""Fonksiyonlara başlangıç testi yazar

Kullanım: python kodlar/30-kod/kod_test_uret.py [dosya]
  dosya: varsayılan ornek/kod.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import ast
dosya = A(1, "ornek/kod.py"); m = os.path.splitext(os.path.basename(dosya))[0]; F = [f for f in ast.parse(open(dosya, encoding="utf-8").read()).body if isinstance(f, ast.FunctionDef)]
open(f"cikti/test_{m}.py", "w", encoding="utf-8").write(f"import pytest\nfrom {m} import {', '.join(f.name for f in F)}\n\n" + "\n\n".join(f"def test_{f.name}():\n    pytest.skip('Girdi ve beklenen sonucu yazın')\n    assert {f.name}({', '.join(a.arg + '=...' for a in f.args.args)}) == ..." for f in F) + "\n"); print(len(F), "test taslağı")
