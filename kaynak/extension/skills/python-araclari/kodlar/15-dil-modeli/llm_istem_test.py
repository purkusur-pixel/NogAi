"""İki istemi örneklerle karşılaştırıp puanlar

Kullanım: python kodlar/15-dil-modeli/llm_istem_test.py [B1]
  B1: varsayılan Özetle: 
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
A1, B1 = A(1, "Özetle: "), A(2, "Tek cümleyle, sayıları koruyarak özetle: "); O = [p for p in open("ornek/metin.txt", encoding="utf-8").read().split("\n\n") if p.strip()]
for ad, i in (("A", A1), ("B", B1)): p = [int((re.findall(r"[1-5]", sor(f"Özeti doğruluk ve kısalık için 1 ile 5 arası tek rakamla puanla.\nMETİN: {m}\nÖZET: {sor(i + m)}")) or [0])[0]) for m in O]; print(ad, "ortalama:", sum(p) / len(p))
