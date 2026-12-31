"""Adımlardan tek dosyalık web kılavuzu yapar

Kullanım: python kodlar/03-kilavuz/kilavuz_html.py [dosya]
  dosya: varsayılan ornek/adimlar.json
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import base64, html, json
dosya = A(1, "ornek/adimlar.json"); v = json.load(open(dosya, encoding="utf-8")); s = ""
for i, a in enumerate(v["adimlar"], 1): s += f'<section><h2>{i}. {html.escape(a["aciklama"])}</h2><img alt="Adım {i}" src="data:image/png;base64,{base64.b64encode(open(a["resim"], "rb").read()).decode()}"></section>'
open("cikti/kilavuz.html", "w", encoding="utf-8").write(f'<!doctype html><meta charset="utf-8"><title>{html.escape(v["baslik"])}</title><style>body{{max-width:800px;margin:40px auto;padding:0 16px;font:17px/1.6 system-ui}}img{{max-width:100%;border:1px solid #ccc;border-radius:8px}}h2{{font-size:20px}}</style><h1>{html.escape(v["baslik"])}</h1>{s}')
