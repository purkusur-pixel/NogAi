"""Uzun belgeyi parça parça özetler

Kullanım: python kodlar/15-dil-modeli/llm_ozetle.py [belge]
  belge: varsayılan ornek/metin.txt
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


belge = A(1, "ornek/metin.txt"); m = open(belge, encoding="utf-8").read(); P = [m[i:i + 12000] for i in range(0, len(m), 12000)]; o = [sor("Bu parçayı ana noktalarıyla özetle:\n" + p) for p in P]; print(o[0] if len(o) == 1 else sor("Bu özetleri tek özet yap:\n" + "\n".join(o)))
