"""Organizasyon şeması

Kullanım: python kodlar/10-cizim/cizim_organizasyon.py
Kurulum: pip install graphviz
Gerekir: Graphviz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import graphviz
K = [k.split(">") for k in A(1, "Genel Müdür>Satış;Genel Müdür>Yazılım;Yazılım>Mobil;Yazılım>Web").split(";")]; g = graphviz.Digraph(format="png", graph_attr={"splines": "ortho"}, node_attr={"shape": "box", "style": "filled", "fillcolor": "#fff4dc", "fontname": "DejaVu Sans"}, edge_attr={"arrowhead": "none"}); g.edges(K); g.render("cikti/organizasyon", cleanup=True)
