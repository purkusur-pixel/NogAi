"""Adresi koordinata çevirir

Kullanım: python kodlar/26-harita-tarih/har_koordinat.py
Kurulum: pip install geopy
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from geopy.geocoders import Nominatim
y = Nominatim(user_agent="python-araclari-ornek").geocode(A(1, "Kızılay, Ankara")); print(y.address, y.latitude, y.longitude) if y else print("Bulunamadı")
