"""Discord kanalına mesaj yollar (webhook)

Kullanım: python kodlar/19-web/web_discord.py
Kurulum: pip install httpx
Gerekir: internet, DISCORD_WEBHOOK
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import httpx
print(httpx.post(os.environ["DISCORD_WEBHOOK"], json={"content": A(1, "Merhaba!")}).status_code)
