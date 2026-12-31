"""Raspberry Pi ile sıcaklığa göre fan çalıştırır

Kullanım: python kodlar/29-donanim/don_pi_sicaklik.py
Kurulum: pip install gpiozero
Gerekir: Raspberry Pi
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from gpiozero import CPUTemperature, OutputDevice
from time import sleep
fan, c = OutputDevice(int(A(1, "18"))), CPUTemperature()
while True:
    if c.temperature > 65: fan.on()
    elif c.temperature < 55: fan.off()
    sleep(5)
