"""Hava durumu tahmini (Open-Meteo, anahtarsız)

Kullanım: python kodlar/19-web/web_hava.py [sehir]
  sehir: varsayılan Ankara
Kurulum: pip install httpx
Gerekir: internet
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx
sehir = A(1, "Ankara"); y = httpx.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": sehir, "count": 1, "language": "tr"}).json()["results"][0]; h = httpx.get("https://api.open-meteo.com/v1/forecast", params={"latitude": y["latitude"], "longitude": y["longitude"], "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max", "timezone": "auto"}).json()["daily"]; print(y["name"], y.get("admin1"))
for g, u, a, p in zip(*h.values()): print(g, f"{a:.0f}-{u:.0f}°C  yağış %{p}")
