"""Merkez Bankası kurlarını çeker

Kullanım: python kodlar/19-web/web_doviz.py
Kurulum: pip install httpx
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx, xml.etree.ElementTree as E
k = E.fromstring(httpx.get("https://www.tcmb.gov.tr/kurlar/today.xml", timeout=20).content); print("Tarih:", k.get("Tarih"))
for c in k.findall("Currency"):
    if c.get("Kod") in A(1, "USD,EUR,GBP").split(","): print(c.get("Kod"), "alış", c.findtext("ForexBuying"), "satış", c.findtext("ForexSelling"))
