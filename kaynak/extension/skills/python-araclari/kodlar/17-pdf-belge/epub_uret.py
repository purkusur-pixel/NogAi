"""Metinden e-kitap (EPUB) üretir

Kullanım: python kodlar/17-pdf-belge/epub_uret.py [dosya] [ad]
  dosya: varsayılan ornek/metin.txt
  ad: varsayılan Örnek Kitap
Kurulum: pip install ebooklib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import html
from ebooklib import epub
dosya = A(1, "ornek/metin.txt"); ad = A(2, "Örnek Kitap"); k = epub.EpubBook(); k.set_identifier("ornek-1"); k.set_title(ad); k.set_language("tr"); B = []
for i, p in enumerate(x for x in open(dosya, encoding="utf-8").read().split("\n\n") if x.strip()): b = epub.EpubHtml(title=f"Bölüm {i + 1}", file_name=f"b{i}.xhtml", lang="tr"); b.content = f"<h1>Bölüm {i + 1}</h1><p>{html.escape(p)}</p>"; k.add_item(b); B.append(b)
k.toc = B; k.spine = ["nav", *B]; k.add_item(epub.EpubNcx()); k.add_item(epub.EpubNav()); epub.write_epub("cikti/kitap.epub", k)
