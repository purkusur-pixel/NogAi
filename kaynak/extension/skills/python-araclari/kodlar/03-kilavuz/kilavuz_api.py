"""Python dosyasındaki fonksiyonlardan başvuru belgesi yazar

Kullanım: python kodlar/03-kilavuz/kilavuz_api.py [dosya]
  dosya: varsayılan ornek/kod.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import ast
dosya = A(1, "ornek/kod.py"); s = f"# {os.path.basename(dosya)}\n\n"
for f in ast.parse(open(dosya, encoding="utf-8").read()).body:
    if isinstance(f, (ast.FunctionDef, ast.ClassDef)): s += f"## {f.name}({ast.unparse(f.args) if hasattr(f, 'args') else ''})\n\n{ast.get_docstring(f) or 'Açıklama yok.'}\n\n"
open("cikti/basvuru.md", "w", encoding="utf-8").write(s)
