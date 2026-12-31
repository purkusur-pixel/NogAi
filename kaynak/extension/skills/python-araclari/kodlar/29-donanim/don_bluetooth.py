"""Yakındaki Bluetooth cihazlarını tarar

Kullanım: python kodlar/29-donanim/don_bluetooth.py
Kurulum: pip install bleak
Gerekir: Bluetooth
"""
import os, sys


import asyncio
from bleak import BleakScanner
for d, r in sorted(asyncio.run(BleakScanner.discover(8, return_adv=True)).values(), key=lambda x: -x[1].rssi): print(r.rssi, "dBm", d.name or "adsız", d.address)
