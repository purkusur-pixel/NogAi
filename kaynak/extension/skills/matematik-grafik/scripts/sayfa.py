"""Tek dosyalık, internetsiz çalışan HTML sayfası kurar. Kütüphaneler sayfanın içine gömülür."""
from __future__ import annotations

import html
import json
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
LISANS = {"d3.min.js": "D3 7.9.2, ISC, Mike Bostock", "three.min.js": "three.js 0.188.0, MIT, three.js authors", "viz-global.js": "Viz.js 3.32.0, MIT, Michael Daines; Graphviz 16.1.3, EPL 2.0; Expat, MIT", "acorn.js": "Acorn 8.19.2, MIT"}


def _oku(ad: str) -> str:
    return ((KOK / "sablon" / ad[1:]) if ad[0] == "@" else KOK / "kutuphane" / ad).read_text(encoding="utf-8").replace("</script", "<\\/script").replace("<!--", "<\\!--")


def sayfa(baslik: str, veri, betikler: list[str], css: str = "", on_kod: str = "", son_kod: str = "", wasm: bool = False, govde: str = "") -> str:
    """betikler: kutuphane/ altındaki ad veya '@' ile sablon/ altındaki ad. veri sayfada VERI olur."""
    csp = f"default-src 'none'; script-src 'unsafe-inline'{' ' + chr(39) + 'wasm-unsafe-eval' + chr(39) if wasm else ''}; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; base-uri 'none'; form-action 'none'"
    j = json.dumps(veri, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    lis = "; ".join(LISANS[b] for b in betikler if b in LISANS)
    s = [f'<!doctype html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{csp}">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
         f"<title>{html.escape(baslik)}</title>\n" + (f"<!-- Kullanılan kütüphaneler: {html.escape(lis)} -->\n" if lis else "") + f"<style>\n{_oku('@ortak.css')}\n{_oku('@' + css) if css else ''}\n</style>\n</head>\n<body>\n{govde or '<div id=kok></div>'}\n"]
    kac = lambda k: k.replace("</script", "<\\/script").replace("<!--", "<\\!--")
    s.append(f"<script>const VERI = {j};</script>\n")
    if on_kod:
        s.append(f"<script>{kac(on_kod)}</script>\n")
    s += [f"<script>{_oku(b)}</script>\n" for b in ["@ortak.js", *betikler]]
    if son_kod:
        s.append(f"<script>{kac(son_kod)}</script>\n")
    return "".join(s) + "</body>\n</html>\n"
