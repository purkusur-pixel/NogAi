"""Belgeye soru sorar, kaynağını gösterir (RAG)

Kullanım: python kodlar/15-dil-modeli/llm_belge_sor.py [belge] [soru]
  belge: varsayılan ornek/metin.txt
  soru: varsayılan Türkiye'nin başkenti neresi?
Kurulum: pip install openai rank-bm25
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
from rank_bm25 import BM25Okapi
belge = A(1, "ornek/metin.txt"); soru = A(2, "Türkiye'nin başkenti neresi?"); P = [p.strip() for p in re.split(r"\n\s*\n", open(belge, encoding="utf-8").read()) if p.strip()]; t = lambda s: [k[:5] for k in re.findall(r"\w+", s.lower())]; p = BM25Okapi([t(x) for x in P]).get_scores(t(soru)); en = sorted(range(len(P)), key=lambda i: -p[i])[:4]
print(sor("Yalnızca kaynaklara dayanarak yanıtla, [numara] ile kaynak göster, yoksa 'bulamadım' de.\n" + "\n".join(f"[{i + 1}] {P[i]}" for i in en) + "\nSORU: " + soru)); print("Kullanılan parçalar:", [i + 1 for i in en])
