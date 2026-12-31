"""Adım açıklamalarını yapay zekâya düzelttirir

Kullanım: python kodlar/03-kilavuz/kilavuz_aciklama_yaz.py [dosya]
  dosya: varsayılan ornek/adimlar.json
Kurulum: pip install openai
Gerekir: LLM_KEY
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def sor(istem, model=None):
    """OpenAI uyumlu bir dil modeline sorar. LLM_KEY gerekli; LLM_URL ve LLM_MODEL isteğe bağlı."""
    from openai import OpenAI
    c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"])
    y = c.chat.completions.create(model=model or os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=[{"role": "user", "content": istem}])
    return y.choices[0].message.content


import json
dosya = A(1, "ornek/adimlar.json"); v = json.load(open(dosya, encoding="utf-8"))
for a in v["adimlar"]: a["aciklama"] = sor("Bu kılavuz adımını tek cümle, açık ve emir kipiyle yeniden yaz, yalnızca cümleyi ver: " + a["aciklama"]).strip()
json.dump(v, open("cikti/adimlar_yeni.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
