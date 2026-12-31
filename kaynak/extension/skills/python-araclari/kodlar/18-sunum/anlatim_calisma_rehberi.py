"""Belgeden özet, sözlük ve soru içeren çalışma rehberi

Kullanım: python kodlar/18-sunum/anlatim_calisma_rehberi.py [belge]
  belge: varsayılan ornek/metin.txt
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


belge = A(1, "ornek/metin.txt"); m = open(belge, encoding="utf-8").read(); y = "\n\n".join(f"## {b}\n{sor(i + ' Yalnızca belgeye dayan.' + chr(10) + m)}" for b, i in {"Kısa özet": "Belgeyi 5 cümleyle özetle.", "Kavramlar": "Önemli kavramları tek cümlelik tanımlarıyla listele.", "Sorular": "Beş açık uçlu soru ve cevabını yaz.", "Zaman çizelgesi": "Varsa olayları tarih sırasıyla yaz."}.items()); open("cikti/rehber.md", "w", encoding="utf-8").write(y); print(y[:400])
