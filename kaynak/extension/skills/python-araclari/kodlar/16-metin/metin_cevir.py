"""Metni başka dile çevirir

Kullanım: python kodlar/16-metin/metin_cevir.py [metin] [dil]
  metin: varsayılan ornek/metin.txt
  dil: varsayılan İngilizce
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


metin = A(1, "ornek/metin.txt"); dil = A(2, "İngilizce"); m = open(metin, encoding="utf-8").read() if os.path.exists(metin) else metin; y = "\n\n".join(sor(f"{dil} diline çevir, yalnızca çeviriyi yaz:\n{p}") for p in m.split("\n\n")); open("cikti/ceviri.txt", "w", encoding="utf-8").write(y); print(y)
