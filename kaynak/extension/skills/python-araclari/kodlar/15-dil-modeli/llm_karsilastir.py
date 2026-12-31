"""Aynı soruyu birden çok modele sorup süre ölçer

Kullanım: python kodlar/15-dil-modeli/llm_karsilastir.py [soru]
  soru: varsayılan Kara delik nedir? Tek cümle.
Kurulum: pip install openai
Gerekir: LLM_KEY
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

def sor(istem, model=None):
    """OpenAI uyumlu bir dil modeline sorar. LLM_KEY gerekli; LLM_URL ve LLM_MODEL isteğe bağlı."""
    from openai import OpenAI
    c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"])
    y = c.chat.completions.create(model=model or os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=[{"role": "user", "content": istem}])
    return y.choices[0].message.content


import time
soru = A(1, "Kara delik nedir? Tek cümle."); 
for m in A(2, "deepseek-v4.1-flash,glm-5.3").split(","): t = time.time(); y = sor(soru, m); print(f"--- {m} ({time.time() - t:.1f} sn)\n{y}\n")
