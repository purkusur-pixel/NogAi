"""Tarayıcıda ok tuşlarıyla ilerleyen sunum

Kullanım: python kodlar/18-sunum/sunum_html.py [dosya]
  dosya: varsayılan ornek/notlar.md
Kurulum: pip install markdown
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import markdown
dosya = A(1, "ornek/notlar.md"); m = open(dosya, encoding="utf-8").read(); S = [("## " if i else "") + p for i, p in enumerate(m.split("\n## "))]
open("cikti/sunum.html", "w", encoding="utf-8").write('<!doctype html><html lang="tr"><meta charset="utf-8"><title>Sunum</title><style>body{margin:0;background:#101a2c;color:#fff;font:3.2vw/1.5 system-ui}section{display:none;height:100vh;box-sizing:border-box;padding:8vh 9vw;flex-direction:column;justify-content:center}section.a{display:flex}h1{font-size:7vw}h2{font-size:4.6vw;color:#ffd166}</style>' + "".join(f"<section>{markdown.markdown(p)}</section>" for p in S) + '<script>let i=0,s=document.querySelectorAll("section"),g=n=>{s[i].classList.remove("a");i=Math.max(0,Math.min(s.length-1,n));s[i].classList.add("a")};g(0);onkeydown=e=>{if(["ArrowRight"," "].includes(e.key))g(i+1);if(e.key=="ArrowLeft")g(i-1)};onclick=()=>g(i+1)</script></html>')
