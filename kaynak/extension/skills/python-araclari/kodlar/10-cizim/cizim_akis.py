"""Metin tarifinden akış diyagramı

Kullanım: python kodlar/10-cizim/cizim_akis.py [tarif]
  tarif: varsayılan Başla>Veri var mı?;Veri var mı?>İşle:Evet;Veri var mı?>Bitir:Hayır;İşle>Bitir
Kurulum: pip install graphviz
Gerekir: Graphviz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import graphviz
tarif = A(1, "Başla>Veri var mı?;Veri var mı?>İşle:Evet;Veri var mı?>Bitir:Hayır;İşle>Bitir"); g = graphviz.Digraph(format="png", node_attr={"shape": "box", "style": "rounded,filled", "fillcolor": "#eaf1ff", "fontname": "DejaVu Sans"}, edge_attr={"fontname": "DejaVu Sans"})
for k in tarif.split(";"):
    a, b = k.split(">"); b, _, e = b.partition(":")
    for n in (a, b): g.node(n, shape="diamond" if n.endswith("?") else "box")
    g.edge(a, b, e)
g.render("cikti/akis", cleanup=True)
