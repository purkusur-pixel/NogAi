"""Fare altındaki pikselin rengini yazar

Kullanım: python kodlar/02-ekran/renk_sec.py
Kurulum: pip install pyautogui
Gerekir: ekran
"""
import os, sys


import pyautogui
x, y = pyautogui.position(); r = pyautogui.screenshot().getpixel((x, y)); print((x, y), "#%02x%02x%02x" % r[:3])
