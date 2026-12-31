"""Belirli saatlerde hatırlatır (ilaç, su)

Kullanım: python kodlar/28-gunluk/gun_hatirlat.py
Kurulum: pip install schedule
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import schedule, time
S = [s.split("=") for s in A(1, "09:00=Su iç;21:00=Kitap oku").split(";")]; [schedule.every().day.at(s).do(print, "\a" + m, flush=True) for s, m in S]; print("Sıradaki:", schedule.next_run())
while A(2, "deneme") != "deneme": schedule.run_pending(); time.sleep(10)
