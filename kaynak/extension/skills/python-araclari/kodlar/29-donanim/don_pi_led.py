"""Raspberry Pi'de LED yakıp söndürür

Kullanım: python kodlar/29-donanim/don_pi_led.py
Kurulum: pip install gpiozero
Gerekir: Raspberry Pi
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from gpiozero import LED
from time import sleep
l = LED(int(A(1, "17")))
for _ in range(int(A(2, "10"))): l.toggle(); sleep(.5)
