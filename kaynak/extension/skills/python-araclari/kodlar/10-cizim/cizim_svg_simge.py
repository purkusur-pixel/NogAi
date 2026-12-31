"""Kodla SVG simge seti üretir

Kullanım: python kodlar/10-cizim/cizim_svg_simge.py [renk]
  renk: varsayılan #1f5fd0
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

S = {"ev": "M3 11 12 3l9 8M5 10v10h14V10", "ara": "M10 4a6 6 0 1 0 0 12 6 6 0 0 0 0-12M15 15l6 6", "onay": "M4 12l5 5L20 6", "arti": "M12 4v16M4 12h16", "kalp": "M12 20S4 15 4 9a4 4 0 0 1 8-1 4 4 0 0 1 8 1c0 6-8 11-8 11"}; renk = A(1, "#1f5fd0")
for ad, d in S.items(): open(f"cikti/simge_{ad}.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{renk}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></svg>')
