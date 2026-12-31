"""Bir betiği her gün belli saatte çalıştırır

Kullanım: python kodlar/20-dosya/sistem_zamanla.py [saat] [komut] [deneme]
  saat: varsayılan 08:00
  komut: varsayılan kodlar/19-web/web_rss_haber.py
  deneme: varsayılan deneme
Kurulum: pip install schedule
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import schedule, subprocess, time
saat = A(1, "08:00"); komut = A(2, "kodlar/19-web/web_rss_haber.py"); deneme = A(3, "deneme") == "deneme"; schedule.every().day.at(saat).do(lambda: subprocess.run([sys.executable, komut])); print("Sonraki çalışma:", schedule.next_run())
while not deneme: schedule.run_pending(); time.sleep(20)
