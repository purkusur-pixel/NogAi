"""İki metnin farkını renkli HTML yapar

Kullanım: python kodlar/16-metin/metin_fark.py [bir] [iki]
  bir: varsayılan ornek/metin.txt
  iki: varsayılan ornek/metin2.txt
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import difflib
bir = A(1, "ornek/metin.txt"); iki = A(2, "ornek/metin2.txt"); a, b = [open(p, encoding="utf-8").read().replace(". ", ".\n").splitlines() for p in (bir, iki)]; open("cikti/fark.html", "w", encoding="utf-8").write(difflib.HtmlDiff(wrapcolumn=60).make_file(a, b, bir, iki, context=True)); print(*[s for s in difflib.unified_diff(a, b, lineterm="", n=0) if s[0] in "+-"][2:], sep="\n")
