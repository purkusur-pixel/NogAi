"""Metinden kelime bulutu

Kullanım: python kodlar/09-grafik/grafik_kelime_bulutu.py [dosya]
  dosya: varsayılan ornek/metin.txt
Kurulum: pip install wordcloud matplotlib
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from matplotlib import font_manager
from wordcloud import WordCloud
dosya = A(1, "ornek/metin.txt"); D = "ve bir bu da de ile en için çok ise olan ya her".split()
WordCloud(width=1200, height=600, background_color="white", stopwords=set(D), font_path=font_manager.findfont("DejaVu Sans")).generate(open(dosya, encoding="utf-8").read()).to_file("cikti/bulut.png")
