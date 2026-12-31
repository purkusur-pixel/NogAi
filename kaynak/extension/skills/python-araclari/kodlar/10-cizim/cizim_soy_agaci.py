"""Soy ağacı çizer

Kullanım: python kodlar/10-cizim/cizim_soy_agaci.py [K]
  K: varsayılan Hasan+Emine>Ali,Fatma;Ali+Zeynep>Can,Ece
Kurulum: pip install graphviz
Gerekir: Graphviz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import graphviz
K = A(1, "Hasan+Emine>Ali,Fatma;Ali+Zeynep>Can,Ece").split(";"); g = graphviz.Digraph(format="png", node_attr={"shape": "box", "style": "rounded,filled", "fillcolor": "#eef7ee", "fontname": "DejaVu Sans"}, edge_attr={"arrowhead": "none"})
for i, k in enumerate(K):
    e, c = k.split(">"); g.node(f"e{i}", "", shape="point")
    for x in e.split("+"): g.edge(x, f"e{i}")
    for x in c.split(","): g.edge(f"e{i}", x)
g.render("cikti/soyagaci", cleanup=True)
