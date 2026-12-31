"""Belirtilen noktaya gidip tıklar

Kullanım: python kodlar/02-ekran/fare_tiklat.py [x] [y]
  x: varsayılan 200
  y: varsayılan 200
Kurulum: pip install pyautogui
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pyautogui
x = int(A(1, "200")); y = int(A(2, "200")); pyautogui.moveTo(x, y, duration=0.5); pyautogui.click()
