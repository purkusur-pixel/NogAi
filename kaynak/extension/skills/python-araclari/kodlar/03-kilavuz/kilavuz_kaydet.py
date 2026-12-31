"""Tıkladıkça ekran görüntüsü alıp adım adım kılavuz verisi toplar (ESC bitirir)

Kullanım: python kodlar/03-kilavuz/kilavuz_kaydet.py [baslik]
  baslik: varsayılan Kılavuz
Kurulum: pip install pynput mss
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import json, mss, mss.tools
from pynput import mouse, keyboard
baslik = A(1, "Kılavuz"); adimlar = []
def tik(x, y, dugme, basildi):
    if basildi:
        with mss.mss() as s:
            m = next((m for m in s.monitors[1:] if m["left"] <= x < m["left"] + m["width"] and m["top"] <= y < m["top"] + m["height"]), s.monitors[1])
            k = s.grab(m); ad = f"cikti/adim_{len(adimlar) + 1:02d}.png"; mss.tools.to_png(k.rgb, k.size, output=ad)
        adimlar.append({"resim": ad, "x": x - m["left"], "y": y - m["top"], "aciklama": f"{len(adimlar) + 1}. adımın açıklamasını yazın."}); print(ad)
f = mouse.Listener(on_click=tik); f.start(); print("Kayıt başladı. Şifre ekranlarında kayıt yapmayın. Bitirmek için ESC.")
with keyboard.Listener(on_release=lambda t: False if t == keyboard.Key.esc else None) as k: k.join()
f.stop(); json.dump({"baslik": baslik, "adimlar": adimlar}, open("cikti/adimlar.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
