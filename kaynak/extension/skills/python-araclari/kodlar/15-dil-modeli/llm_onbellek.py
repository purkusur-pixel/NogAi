"""Aynı soruyu ikinci kez sormaz, kotayı korur

Kullanım: python kodlar/15-dil-modeli/llm_onbellek.py [soru]
  soru: varsayılan Su kaç derecede kaynar?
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


import hashlib, sqlite3
soru = A(1, "Su kaç derecede kaynar?"); k = hashlib.sha256(soru.encode()).hexdigest()
with sqlite3.connect("cikti/onbellek.db") as b:
    b.execute("CREATE TABLE IF NOT EXISTS o(k TEXT PRIMARY KEY, y TEXT)"); r = b.execute("SELECT y FROM o WHERE k=?", (k,)).fetchone()
    if r: print("(önbellekten)", r[0])
    else: y = sor(soru); b.execute("INSERT INTO o VALUES(?,?)", (k, y)); print(y)
