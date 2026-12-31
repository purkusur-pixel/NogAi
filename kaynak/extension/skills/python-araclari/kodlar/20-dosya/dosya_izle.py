"""Klasördeki değişiklikleri anında bildirir

Kullanım: python kodlar/20-dosya/dosya_izle.py [klasor] [sure]
  klasor: varsayılan cikti
  sure: varsayılan 2
Kurulum: pip install watchdog
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import time
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
class I(FileSystemEventHandler):
    def on_any_event(s, o):
        if o.event_type in ("created", "modified", "deleted", "moved") and not o.is_directory: print(time.strftime("%H:%M:%S"), o.event_type, o.src_path, flush=True)
klasor = A(1, "cikti"); sure = float(A(2, "2")); g = Observer(); g.schedule(I(), klasor, recursive=True); g.start(); time.sleep(.3); open(os.path.join(klasor, "izle.txt"), "w").write("x") if klasor == "cikti" else None; time.sleep(sure); g.stop(); g.join()
