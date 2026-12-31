"""Kodu acemiye anlatır

Kullanım: python kodlar/15-dil-modeli/llm_kod_acikla.py [dosya]
  dosya: varsayılan ornek/kod.py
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


dosya = A(1, "ornek/kod.py"); print(sor("Bu kodu programlamaya yeni başlayan birine adım adım, Türkçe anlat. Hata görürsen söyle.\n" + open(dosya, encoding="utf-8").read()))
