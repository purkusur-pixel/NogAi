"""Markdown'dan renkli, düzenli PowerPoint hazırlar

Kullanım: python kodlar/18-sunum/sunum_yap.py [dosya]
  dosya: varsayılan ornek/notlar.md
Kurulum: pip install python-pptx
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from pptx import Presentation
from pptx.dml.color import RGBColor as C
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches as I, Pt
dosya = A(1, "ornek/notlar.md"); renk = C.from_string(A(2, "1F5FD0")); p = Presentation(); p.slide_width, p.slide_height = I(13.333), I(7.5); B = []; ana = "Sunum"
for s in open(dosya, encoding="utf-8").read().splitlines():
    if s.startswith("## "): B.append((s[3:], []))
    elif s.startswith("# "): ana = s[2:]
    elif s.strip() and B: B[-1][1].append(s.removeprefix("- "))
def yaz(s, m, x, y, g, h, b, r, kalin=False):
    t = s.shapes.add_textbox(I(x), I(y), I(g), I(h)).text_frame; t.word_wrap = True
    for i, satir in enumerate(m if isinstance(m, list) else [m]): q = t.paragraphs[0] if i == 0 else t.add_paragraph(); q.space_after = Pt(16); k = q.add_run(); k.text = satir; k.font.size = Pt(b); k.font.bold = kalin; k.font.color.rgb = r; k.font.name = "Calibri"
def kutu(s, x, y, g, h, r): k = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x), I(y), I(g), I(h)); k.fill.solid(); k.fill.fore_color.rgb = r; k.line.fill.background()
s = p.slides.add_slide(p.slide_layouts[6]); kutu(s, 0, 0, 13.333, 7.5, renk); yaz(s, ana, 1, 2.7, 11.3, 2, 54, C(255, 255, 255), True)
for i, (b, m) in enumerate(B, 2): s = p.slides.add_slide(p.slide_layouts[6]); kutu(s, 0, 0, .35, 7.5, renk); yaz(s, b, 1, .6, 11.3, 1.1, 38, C(25, 32, 45), True); yaz(s, m, 1, 2, 11, 4.6, 26, C(60, 68, 82)); yaz(s, str(i), 12.3, 6.8, .8, .5, 14, C(140, 146, 156))
p.save("cikti/sunum.pptx"); print(len(B) + 1, "slayt")
