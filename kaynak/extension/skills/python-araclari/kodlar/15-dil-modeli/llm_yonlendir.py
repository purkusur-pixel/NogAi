"""Kolay işi ucuz, zor işi güçlü modele yollar

Kullanım: python kodlar/15-dil-modeli/llm_yonlendir.py [is_]
  is_: varsayılan Bu fonksiyondaki yarış durumunu bul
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


import re
is_ = A(1, "Bu fonksiyondaki yarış durumunu bul"); z = int((re.findall(r"[1-5]", sor(f"Bu işin zorluğunu 1 ile 5 arası tek rakamla yaz: {is_}")) or ["3"])[0]); m = "glm-5.3" if z >= 4 else "deepseek-v4.1-flash"; print(f"Zorluk {z} -> {m}\n", sor(is_, m))
