"""İşlemci, bellek ve disk durumunu izler

Kullanım: python kodlar/20-dosya/sistem_izle.py
Kurulum: pip install psutil
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import psutil
for _ in range(int(A(1, "2"))): print(f"İşlemci %{psutil.cpu_percent(1):.0f} | Bellek %{psutil.virtual_memory().percent:.0f} | Disk %{psutil.disk_usage(os.path.abspath(os.sep)).percent:.0f}")
for p in sorted(psutil.process_iter(["name", "memory_info"]), key=lambda p: -(p.info["memory_info"].rss if p.info["memory_info"] else 0))[:5]: print(f"{p.info['memory_info'].rss / 1e6:7.0f} MB  {p.info['name']}")
