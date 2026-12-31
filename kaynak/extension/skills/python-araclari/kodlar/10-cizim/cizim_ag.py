"""İlişki ağını çizer, en merkezi kişiyi bulur

Kullanım: python kodlar/10-cizim/cizim_ag.py
Kurulum: pip install networkx matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt, networkx as nx
B = [k.split("-") for k in A(1, "Ali-Ece,Ali-Can,Ece-Can,Can-Naz,Naz-Efe,Efe-Su,Naz-Su").split(",")]; g = nx.Graph(B); m = nx.betweenness_centrality(g); nx.draw(g, nx.spring_layout(g, seed=3), with_labels=True, node_size=[900 + 4000 * m[n] for n in g], node_color="#9cc2ff"); plt.savefig("cikti/ag.png", dpi=150); print("En merkezi:", max(m, key=m.get))
