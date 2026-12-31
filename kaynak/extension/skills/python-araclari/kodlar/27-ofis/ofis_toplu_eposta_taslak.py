"""Kişiye özel e-posta taslakları hazırlar (göndermez)

Kullanım: python kodlar/27-ofis/ofis_toplu_eposta_taslak.py [kisiler]
  kisiler: varsayılan (boş)
Kurulum: pip install jinja2
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import csv, io
from email.message import EmailMessage
from jinja2 import Template
kisiler = A(1, ""); K = list(csv.DictReader(open(kisiler, encoding="utf-8") if kisiler else io.StringIO("ad,eposta,konu\nAyşe,ayse@example.com,Rapor\nCan,can@example.com,Teklif"))); s = Template("Merhaba {{ ad }},\n\n{{ konu }} hakkındaki dosyayı hazırladım. Uygun olduğunuzda bakabilir misiniz?\n\nTeşekkürler")
for k in K: m = EmailMessage(); m["To"], m["Subject"], m["X-Unsent"] = k["eposta"], k["konu"], "1"; m.set_content(s.render(k)); open(f"cikti/taslak_{k['ad']}.eml", "wb").write(bytes(m))
print(len(K), "taslak hazır")
