"""Açık pencereleri yan yana dizer

Kullanım: python kodlar/02-ekran/pencere_diz.py
Kurulum: pip install pygetwindow pyautogui
Gerekir: Windows ekranı
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pyautogui, pygetwindow as gw
p = [w for w in gw.getAllWindows() if w.title and w.visible and not w.isMinimized][:int(A(1, "2"))]; g, h = pyautogui.size()
for i, w in enumerate(p): w.moveTo(i * g // len(p), 0); w.resizeTo(g // len(p), h - 40)
