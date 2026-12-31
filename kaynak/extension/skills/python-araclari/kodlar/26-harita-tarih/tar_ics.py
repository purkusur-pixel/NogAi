"""Etkinlikleri takvim dosyasına (ICS) çevirir

Kullanım: python kodlar/26-harita-tarih/tar_ics.py
Kurulum: pip install ics
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

from datetime import timedelta
from ics import Calendar, Event
c = Calendar()
for e in A(1, "Toplantı=2027-01-05 10:00=60;Diş hekimi=2027-01-08 14:30=30").split(";"): a, b, d = e.split("="); o = Event(name=a, begin=b, duration=timedelta(minutes=int(d))); c.events.add(o)
open("cikti/takvim.ics", "w", encoding="utf-8").write(c.serialize()); print(len(c.events), "etkinlik (saatler UTC yazılır)")
