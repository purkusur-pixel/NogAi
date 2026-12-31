"""PDF'teki tabloları Excel'e aktarır

Kullanım: python kodlar/17-pdf-belge/pdf_tablo_al.py [dosya]
  dosya: varsayılan ornek/belge.pdf
Kurulum: pip install pdfplumber pandas openpyxl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd, pdfplumber
dosya = A(1, "ornek/belge.pdf"); n = 0
with pdfplumber.open(dosya) as p, pd.ExcelWriter("cikti/pdf_tablolar.xlsx") as w:
    for s in p.pages:
        for t in s.extract_tables(): n += 1; pd.DataFrame(t[1:], columns=t[0]).to_excel(w, sheet_name=f"s{s.page_number}_{n}", index=False)
    if not n: pd.DataFrame().to_excel(w, sheet_name="bos")
print(n, "tablo")
