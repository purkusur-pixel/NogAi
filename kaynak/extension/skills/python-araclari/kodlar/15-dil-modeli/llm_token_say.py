"""Metnin kaç token tuttuğunu sayar

Kullanım: python kodlar/15-dil-modeli/llm_token_say.py [dosya]
  dosya: varsayılan ornek/metin.txt
Kurulum: pip install tiktoken
Gerekir: ilk seferde internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import tiktoken
dosya = A(1, "ornek/metin.txt"); m = open(dosya, encoding="utf-8").read(); print(len(tiktoken.get_encoding("o200k_base").encode(m)), "token,", len(m.split()), "kelime (diğer modellerde yaklaşık değerdir)")
