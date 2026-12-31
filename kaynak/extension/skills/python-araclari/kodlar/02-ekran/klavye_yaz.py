"""Seçili pencereye metin yazar (Türkçe için panodan yapıştırır)

Kullanım: python kodlar/02-ekran/klavye_yaz.py [metin]
  metin: varsayılan Merhaba dünya
Kurulum: pip install pyautogui pyperclip
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pyautogui, pyperclip, time
metin = A(1, "Merhaba dünya"); time.sleep(3); pyperclip.copy(metin); pyautogui.hotkey("ctrl", "v")
