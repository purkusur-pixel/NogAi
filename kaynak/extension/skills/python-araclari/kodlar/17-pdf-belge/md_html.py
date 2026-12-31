"""Markdown'ı şık HTML sayfası yapar

Kullanım: python kodlar/17-pdf-belge/md_html.py [dosya]
  dosya: varsayılan ornek/notlar.md
Kurulum: pip install markdown
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import markdown
dosya = A(1, "ornek/notlar.md"); open("cikti/sayfa.html", "w", encoding="utf-8").write('<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>body{max-width:720px;margin:48px auto;padding:0 18px;font:18px/1.65 system-ui;color:#1b1f27}h1,h2{line-height:1.25}code{background:#eef;padding:2px 5px}</style>' + markdown.markdown(open(dosya, encoding="utf-8").read(), extensions=["tables", "fenced_code", "toc"]) + "</html>")
