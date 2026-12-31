"""Klavye yazma hızını ölçer

Kullanım: python kodlar/24-egitim/egt_klavye.py [c]
  c: varsayılan Pijamalı hasta yağız şoföre çabucak güvendi.
Gerekir: klavye girişi
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import difflib, time
c = A(1, "Pijamalı hasta yağız şoföre çabucak güvendi."); print(c); input("Hazırsan Enter"); t = time.time(); y = input("> "); s = time.time() - t; print(f"{len(y) / 5 / (s / 60):.0f} kelime/dk, doğruluk %{difflib.SequenceMatcher(None, c, y).ratio() * 100:.0f}")
