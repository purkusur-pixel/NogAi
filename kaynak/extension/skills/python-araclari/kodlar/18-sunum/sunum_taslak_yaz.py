"""Belgeden sunum taslağı çıkarır

Kullanım: python kodlar/18-sunum/sunum_taslak_yaz.py [belge] [n]
  belge: varsayılan ornek/metin.txt
  n: varsayılan 6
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


belge = A(1, "ornek/metin.txt"); n = A(2, "6"); y = sor(f"Belgeden {n} slaytlık Markdown taslağı yaz. İlk satır '# Başlık', her slayt '## Sonuç cümlesi' ve altında en çok 4 kısa '- madde'. Belgede olmayanı ekleme.\n" + open(belge, encoding="utf-8").read()); open("cikti/taslak.md", "w", encoding="utf-8").write(y); print(y, "\nŞimdi: sunum_yap cikti/taslak.md")
