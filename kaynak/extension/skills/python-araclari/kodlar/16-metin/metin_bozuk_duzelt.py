"""Bozuk Türkçe karakterleri onarır

Kullanım: python kodlar/16-metin/metin_bozuk_duzelt.py
Kurulum: pip install ftfy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import ftfy
print(ftfy.fix_text(A(1, "TÃ¼rkÃ§e karakterler bozulmuÅŸ")))
