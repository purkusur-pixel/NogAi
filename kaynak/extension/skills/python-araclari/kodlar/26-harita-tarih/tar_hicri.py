"""Miladi tarihi hicriye çevirir

Kullanım: python kodlar/26-harita-tarih/tar_hicri.py
Kurulum: pip install hijridate
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from datetime import date
from hijridate import Gregorian
AY = "Muharrem,Safer,Rebiülevvel,Rebiülahir,Cemaziyelevvel,Cemaziyelahir,Recep,Şaban,Ramazan,Şevval,Zilkade,Zilhicce".split(","); h = Gregorian.fromisoformat(A(1, date.today().isoformat())).to_hijri(); print(h.day, AY[h.month - 1], h.year, "(Ümmülkura takvimi; Diyanet ile bir gün oynayabilir)")
