"""Dizenin aruz hecelerini (açık/kapalı) çıkarır

Kullanım: python kodlar/16-metin/metin_aruz.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

# Kısa ünlüyle biten hece açık (.), diğerleri kapalı (-); ulama ve imale elle denetlenmeli
import re
m = re.sub(r"[^\w\s]", "", A(1, "Korkma sönmez bu şafaklarda yüzen al sancak").replace("I", "ı").replace("İ", "i").lower()).replace(" ", ""); h = re.findall(r"[^aeıioöuüâîû]*?[aeıioöuüâîû](?:[^aeıioöuüâîû]+(?![aeıioöuüâîû]))?(?=[^aeıioöuüâîû]?[aeıioöuüâîû]|$)", m); print("-".join(h)); print(" ".join("." if x[-1] in "aeıioöuü" else "-" for x in h))
