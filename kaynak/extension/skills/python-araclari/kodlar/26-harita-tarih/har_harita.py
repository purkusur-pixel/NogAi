"""İşaretli, etkileşimli harita

Kullanım: python kodlar/26-harita-tarih/har_harita.py
Kurulum: pip install folium
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import folium
N = [n.split(":") for n in A(1, "Anıtkabir:39.925:32.837;Ayasofya:41.008:28.980").split(";")]; h = folium.Map(location=[39.5, 31], zoom_start=6); [folium.Marker([float(e), float(b)], popup=a, tooltip=a).add_to(h) for a, e, b in N]; h.fit_bounds([[float(e), float(b)] for _, e, b in N]); h.save("cikti/harita.html")
