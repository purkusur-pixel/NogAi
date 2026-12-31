"""Metinden düzenli JSON çıkarır

Kullanım: python kodlar/15-dil-modeli/llm_json.py [metin]
  metin: varsayılan Ece yarın raporu teslim edecek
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


import json, re
metin = A(1, "Ece yarın raporu teslim edecek"); y = sor(f'Metindeki işleri JSON dizisi olarak ver, alanlar: kisi, is, tarih. Yalnızca JSON yaz.\n{metin}'); print(json.dumps(json.loads(re.search(r"\[.*\]", y, re.S)[0]), ensure_ascii=False, indent=1))
