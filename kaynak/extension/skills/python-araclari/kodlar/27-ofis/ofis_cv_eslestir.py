"""Özgeçmişteki becerileri ilanla karşılaştırır (yalnız beceriye bakar)

Kullanım: python kodlar/27-ofis/ofis_cv_eslestir.py [cv] [ilan]
  cv: varsayılan Python, SQL ve Excel bilgisi. Docker ile proje.
  ilan: varsayılan Python, SQL, Docker ve Kubernetes bilen
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import re
cv = A(1, "Python, SQL ve Excel bilgisi. Docker ile proje."); ilan = A(2, "Python, SQL, Docker ve Kubernetes bilen"); oku = lambda x: open(x, encoding="utf-8").read() if os.path.exists(x) else x; B = "python sql excel docker kubernetes java javascript react aws linux git tableau".split(); b = lambda m: {k for k in B if re.search(rf"\b{k}\b", m.lower())}; c, i = b(oku(cv)), b(oku(ilan)); print("Eşleşen:", sorted(c & i), "| Eksik:", sorted(i - c), "(karar aracı değil, okuma kolaylığı içindir)")
