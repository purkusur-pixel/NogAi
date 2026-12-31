"""Kısayol tuşuna program bağlar

Kullanım: python kodlar/02-ekran/kisayol_ata.py [kisayol] [komut]
  kisayol: varsayılan <ctrl>+<alt>+h
  komut: varsayılan notepad
Kurulum: pip install pynput
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import subprocess
from pynput import keyboard
kisayol = A(1, "<ctrl>+<alt>+h"); komut = A(2, "notepad")
with keyboard.GlobalHotKeys({kisayol: lambda: subprocess.Popen(komut.split())}) as h: print(kisayol, "bekleniyor"); h.join()
