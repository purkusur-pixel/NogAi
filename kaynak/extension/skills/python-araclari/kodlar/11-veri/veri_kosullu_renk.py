"""Excel'e koşullu renk, filtre ve başlık biçimi ekler

Kullanım: python kodlar/11-veri/veri_kosullu_renk.py [dosya]
  dosya: varsayılan ornek/satis1.xlsx
Kurulum: pip install openpyxl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from openpyxl import load_workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Font, PatternFill
dosya = A(1, "ornek/satis1.xlsx"); w = load_workbook(dosya); s = w.active
for h in s[1]: h.font = Font(bold=True, color="FFFFFF"); h.fill = PatternFill("solid", fgColor="1F5FD0")
s.freeze_panes = "A2"; s.auto_filter.ref = s.dimensions; s.conditional_formatting.add(f"F2:F{s.max_row}", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="63BE7B"))
for k in s.columns: s.column_dimensions[k[0].column_letter].width = max(len(str(h.value or "")) for h in k) + 3
w.save("cikti/bicimli.xlsx")
