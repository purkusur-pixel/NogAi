"""Python fonksiyonunun akış diyagramını çizer

Kullanım: python kodlar/30-kod/kod_akis_ciz.py [dosya] [ad]
  dosya: varsayılan ornek/kod.py
  ad: varsayılan ortalama
Kurulum: pip install graphviz
Gerekir: Graphviz
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import ast, graphviz, itertools
dosya = A(1, "ornek/kod.py"); ad = A(2, "ortalama"); f = next(n for n in ast.walk(ast.parse(open(dosya, encoding="utf-8").read())) if isinstance(n, ast.FunctionDef) and n.name == ad); g = graphviz.Digraph(format="png", node_attr={"shape": "box", "style": "filled", "fillcolor": "#eef4ff", "fontname": "DejaVu Sans Mono"}); s = itertools.count(); D = []
def ekle(m, once, sekil="box"): n = str(next(s)); g.node(n, m[:60], shape=sekil); [g.edge(o, n, e) for o, e in once]; return n
def blok(B, o):
    for d in B:
        if isinstance(d, ast.If): n = ekle(ast.unparse(d.test) + "?", o, "diamond"); o = blok(d.body, [(n, "evet")]) + blok(d.orelse, [(n, "hayır")])
        elif isinstance(d, (ast.For, ast.While)): n = ekle(ast.unparse(d).splitlines()[0], o, "hexagon"); D.append((n, [])); [g.edge(a, n, e) for a, e in blok(d.body, [(n, "döngü")])]; o = blok(d.orelse, [(n, "bitti")]) + D.pop()[1]
        elif isinstance(d, (ast.Return, ast.Raise)): ekle(ast.unparse(d), o, "ellipse"); return []
        elif isinstance(d, ast.Break): D[-1][1].extend(o); return []
        elif isinstance(d, ast.Continue): [g.edge(a, D[-1][0], e) for a, e in o]; return []
        elif not (isinstance(d, ast.Expr) and isinstance(d.value, ast.Constant)): o = [(ekle(ast.unparse(d).splitlines()[0], o), "")]
    return o
o = blok(f.body, [(ekle(f"{ad}({ast.unparse(f.args)})", [], "ellipse"), "")]); o and ekle("Bitir", o, "ellipse"); g.render("cikti/kod_akis", cleanup=True)
