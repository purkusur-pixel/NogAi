"""Word dosyası ve dinleme sayfası."""
from __future__ import annotations

import html
from pathlib import Path
from urllib.parse import quote


def word(yol: Path, baslik: str, bolumler: list[dict], not_: str = "") -> None:
    from docx import Document
    from docx.shared import Pt, RGBColor

    temiz = lambda s: "".join(c for c in s if c in "\t\n" or ord(c) >= 32)
    d = Document()
    d.styles["Normal"].font.name = "Calibri"
    d.styles["Normal"].font.size = Pt(11)
    d.add_heading(temiz(baslik), 0)
    if not_:
        d.add_paragraph(temiz(not_))
    for b in bolumler:
        if b.get("baslik"):
            d.add_heading(temiz(b["baslik"]), 1)
        for p in b["metin"].split("\n"):
            if p.strip():
                d.add_paragraph(temiz(p.strip()))
        if b.get("ozgun"):
            d.add_heading("Özgün metin", 2)
            for p in b["ozgun"].split("\n"):
                if p.strip():
                    r = d.add_paragraph().add_run(temiz(p.strip()))
                    r.font.size = Pt(9.5)
                    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    d.save(yol)


def dinleme_sayfasi(yol: Path, baslik: str, bolumler: list[dict]) -> None:
    e = lambda s: html.escape(s, quote=True)
    par = lambda t: "".join(f"<p>{e(p)}</p>" for p in t.split("\n") if p.strip())
    ic = "".join(
        f'<article><h2>{e(b["baslik"])}</h2><audio controls preload="metadata" src="{e(quote(b["ses"]))}"></audio>{par(b["metin"])}'
        + (f"<details><summary>Özgün metin</summary>{par(b['ozgun'])}</details>" if b.get("ozgun") else "") + "</article>"
        for b in bolumler)
    yol.write_text(f"""<!doctype html>
<html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)}</title>
<style>
:root{{color-scheme:light dark;--z:light-dark(#fbfaf7,#17181b);--y:light-dark(#23252a,#e6e4de);--s:light-dark(#686c75,#9b9fa8);--v:light-dark(#1f5fbf,#8ab4f8);--c:light-dark(#dedbd3,#34363c)}}
body{{margin:0;background:var(--z);color:var(--y);font:17px/1.65 Georgia,"Times New Roman",serif}}
main{{max-width:44rem;margin:0 auto;padding:2rem 1.25rem 5rem}}
h1{{font-size:1.7rem;line-height:1.25}}h2{{font-size:1.1rem;line-height:1.4;margin:0 0 .75rem}}
article{{border-top:1px solid var(--c);padding:1.75rem 0}}article.calan h2{{color:var(--v)}}
audio{{width:100%}}summary{{cursor:pointer;color:var(--s)}}details p{{color:var(--s);font-size:.92em}}
.ust{{display:flex;gap:1rem;align-items:center;flex-wrap:wrap;margin:1rem 0 2rem;font-family:system-ui,sans-serif;font-size:15px}}
button,select{{font:inherit;padding:.5rem .9rem;border:1px solid var(--c);border-radius:6px;background:transparent;color:inherit}}
button{{background:var(--v);color:var(--z);border-color:var(--v);cursor:pointer}}
</style>
<main><h1>{e(baslik)}</h1>
<div class="ust"><button id="hepsi">Hepsini sırayla dinle</button><label>Hız <select id="hiz"><option>0.8<option selected>1<option>1.25<option>1.5<option>2</select></label></div>
{ic}</main>
<script>
const s=[...document.querySelectorAll("audio")],hiz=document.getElementById("hiz");let sira=false;
const cal=i=>{{if(s[i]){{s[i].currentTime=0;s[i].play()}}}};
document.getElementById("hepsi").onclick=()=>{{sira=true;cal(0)}};
hiz.onchange=()=>s.forEach(a=>a.playbackRate=+hiz.value);
s.forEach((a,i)=>{{
 a.onplay=()=>{{a.playbackRate=+hiz.value;s.forEach(b=>b!==a&&b.pause());document.querySelectorAll("article").forEach((x,j)=>x.classList.toggle("calan",i===j));
  if(sira)a.parentElement.scrollIntoView({{behavior:"smooth",block:"start"}})}};
 a.onended=()=>sira&&(i+1<s.length?cal(i+1):sira=false)}});
</script></html>""", encoding="utf-8")
