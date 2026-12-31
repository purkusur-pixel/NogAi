"""Akış miktarlarını Sankey ile gösterir

Kullanım: python kodlar/09-grafik/grafik_sankey.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install plotly pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd, plotly.graph_objects as go
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya).groupby(["sehir", "urun"])["tutar"].sum().reset_index(); n = list(d.sehir.unique()) + list(d.urun.unique())
go.Figure(go.Sankey(node={"label": n}, link={"source": d.sehir.map(n.index), "target": d.urun.map(n.index), "value": d.tutar})).write_html("cikti/sankey.html", include_plotlyjs="cdn")
