"""Yürüyüş kaydını haritaya çizer, mesafe hesaplar

Kullanım: python kodlar/26-harita-tarih/har_gpx.py [dosya]
  dosya: varsayılan ornek/rota.gpx
Kurulum: pip install gpxpy folium
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import folium, gpxpy
dosya = A(1, "ornek/rota.gpx"); g = gpxpy.parse(open(dosya, encoding="utf-8")); P = [(p.latitude, p.longitude) for t in g.tracks for s in t.segments for p in s.points]; h = folium.Map(P[0], zoom_start=14); folium.PolyLine(P, color="red", weight=5).add_to(h); h.save("cikti/rota.html"); c = g.get_uphill_downhill(); print(f"{g.length_2d() / 1000:.2f} km, tırmanış {c.uphill:.0f} m, süre {(g.get_duration() or 0) / 60:.0f} dk")
