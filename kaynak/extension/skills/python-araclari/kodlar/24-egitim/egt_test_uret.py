"""Metinden çoktan seçmeli test hazırlar (HTML)

Kullanım: python kodlar/24-egitim/egt_test_uret.py [belge] [n]
  belge: varsayılan ornek/metin.txt
  n: varsayılan 5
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


import html, json, re
belge = A(1, "ornek/metin.txt"); n = A(2, "5"); y = sor(f'Metinden {n} soruluk test hazırla. JSON dizisi ver: [{{"soru":"","secenekler":["","","",""],"dogru":0}}]. Yalnızca JSON.\n' + open(belge, encoding="utf-8").read()); S = json.loads(re.search(r"\[.*\]", y, re.S)[0]); e = html.escape
open("cikti/test.html", "w", encoding="utf-8").write('<!doctype html><meta charset="utf-8"><style>body{font:17px system-ui;max-width:640px;margin:30px auto;padding:0 14px}button{display:block;width:100%;margin:6px 0;padding:10px;font:inherit;text-align:left}</style>' + "".join(f"<h3>{i}. {e(s['soru'])}</h3>" + "".join(f"""<button onclick="this.style.background='{'#bdf0c8' if j == s['dogru'] else '#ffc9c9'}'">{e(c)}</button>""" for j, c in enumerate(s["secenekler"])) for i, s in enumerate(S, 1))); print(len(S), "soru")
