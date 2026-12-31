"""Hafızalı sohbet botu (terminal)

Kullanım: python kodlar/15-dil-modeli/llm_sohbet.py
Kurulum: pip install openai
Gerekir: LLM_KEY, klavye girişi
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from openai import OpenAI
c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"]); G = [{"role": "system", "content": A(1, "Kısa ve net Türkçe yanıt ver.")}]
while (s := input("Sen: ")).strip() not in ("", "çık"):
    G.append({"role": "user", "content": s}); y = c.chat.completions.create(model=os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=G[:1] + G[1:][-20:]).choices[0].message.content; G.append({"role": "assistant", "content": y}); print("Bot:", y)
