"""Markdown başlıklarından zihin haritası

Kullanım: python kodlar/10-cizim/cizim_zihin_haritasi.py [dosya]
  dosya: varsayılan ornek/notlar.md
Kurulum: pip install graphviz
Gerekir: Graphviz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import graphviz
dosya = A(1, "ornek/notlar.md"); g = graphviz.Graph(engine="twopi", format="png", graph_attr={"ranksep": "2.2", "overlap": "false"}, node_attr={"shape": "box", "style": "rounded,filled", "fontname": "DejaVu Sans"}); kok = dal = None
for i, s in enumerate(open(dosya, encoding="utf-8").read().splitlines()):
    n = str(i)
    if s.startswith("# "): g.node(n, s[2:], fillcolor="#1f5fd0", fontcolor="white"); g.attr(root=n); kok = n
    elif s.startswith("## "): g.node(n, s[3:], fillcolor="#bcd3ff"); g.edge(kok, n); dal = n
    elif s.startswith("- "): g.node(n, s[2:], fillcolor="#f2f6ff"); g.edge(dal, n)
g.render("cikti/zihin", cleanup=True)
