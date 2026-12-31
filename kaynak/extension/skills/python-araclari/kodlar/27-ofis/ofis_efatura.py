"""e-Fatura XML'ini okuyup tabloya döker

Kullanım: python kodlar/27-ofis/ofis_efatura.py
Kurulum: pip install lxml pandas openpyxl
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import glob, pandas as pd
from lxml import etree
N = {"c": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2", "a": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"}; R = []
for p in glob.glob(A(1, "ornek/*.xml")):
    k = etree.parse(p, etree.XMLParser(resolve_entities=False, no_network=True)).getroot(); g = lambda y: k.findtext(y, "", N); R.append({"no": g("c:ID"), "tarih": g("c:IssueDate"), "satici": g(".//a:AccountingSupplierParty//a:PartyName/c:Name"), "kalemler": ", ".join(e.text for e in k.findall(".//a:InvoiceLine/a:Item/c:Name", N)), "odenecek": g("a:LegalMonetaryTotal/c:PayableAmount")})
d = pd.DataFrame(R); d.to_excel("cikti/faturalar.xlsx", index=False); print(d.to_string(index=False))
