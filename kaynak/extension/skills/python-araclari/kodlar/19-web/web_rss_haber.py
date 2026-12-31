"""Gazetelerin günlük başlıklarını toplar, aynı haberi birleştirir

Kullanım: python kodlar/19-web/web_rss_haber.py [K]
  K: varsayılan https://feeds.bbci.co.uk/turkce/rss.xml,https://www.aa.com.tr/tr/rss/default?cat=guncel,https://rss.dw.com/rdf/rss-tur-all
Kurulum: pip install feedparser rapidfuzz
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import calendar, feedparser, time
from rapidfuzz import fuzz
K = A(1, "https://feeds.bbci.co.uk/turkce/rss.xml,https://www.aa.com.tr/tr/rss/default?cat=guncel,https://rss.dw.com/rdf/rss-tur-all").split(","); H = []
for k in K:
    f = feedparser.parse(k)
    if not f.entries: print("Okunamadı:", k)
    for e in f.entries:
        z = e.get("published_parsed") or e.get("updated_parsed")
        if z and time.time() - calendar.timegm(z) > 86400: continue
        b = next((h for h in H if fuzz.token_set_ratio(h["b"], e.title) > 75), None)
        if b: b["k"].append((f.feed.get("title", k), e.link))
        else: H.append({"b": e.title, "k": [(f.feed.get("title", k), e.link)]})
m = "# Bugün ne oldu?\n\n" + "".join(f"- **{h['b']}**\n" + "".join(f"  - [{a}]({l})\n" for a, l in h["k"]) for h in sorted(H, key=lambda h: -len(h["k"]))[:30]); open("cikti/haberler.md", "w", encoding="utf-8").write(m); print(m)
