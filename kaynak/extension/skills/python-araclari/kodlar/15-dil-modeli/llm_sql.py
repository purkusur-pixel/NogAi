"""Türkçe soruyu SQL'e çevirip çalıştırır (yalnız okuma)

Kullanım: python kodlar/15-dil-modeli/llm_sql.py [dosya] [soru]
  dosya: varsayılan ornek/satis.csv
  soru: varsayılan Hangi şehirde ne kadar satış var?
Kurulum: pip install openai duckdb pandas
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


import duckdb, re
dosya = A(1, "ornek/satis.csv"); soru = A(2, "Hangi şehirde ne kadar satış var?"); b = duckdb.connect(); b.read_csv(dosya).create("satis"); b.execute("SET enable_external_access=false"); s = re.sub(r"```\w*", "", sor(f"Tablo satis, sütunlar: {b.sql('DESCRIBE satis').fetchall()}. Şu soru için yalnızca tek bir DuckDB SELECT SQL yaz: {soru}")).strip().rstrip(";")
if re.match(r"(?i)(select|with)\b", s) and ";" not in s: print(s); print(b.sql(s).df())
else: print("Güvenli olmayan sorgu reddedildi:", s)
