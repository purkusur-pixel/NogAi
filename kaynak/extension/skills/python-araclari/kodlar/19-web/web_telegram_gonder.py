"""Telegram'a mesaj veya dosya yollar

Kullanım: python kodlar/19-web/web_telegram_gonder.py [m]
  m: varsayılan İş bitti
Kurulum: pip install httpx
Gerekir: internet, TELEGRAM_TOKEN, TELEGRAM_SOHBET
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx
m = A(1, "İş bitti"); u = f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/"; c = {"chat_id": os.environ["TELEGRAM_SOHBET"]}; print((httpx.post(u + "sendDocument", data=c, files={"document": open(m, "rb")}) if os.path.exists(m) else httpx.post(u + "sendMessage", data={**c, "text": m})).json()["ok"])
