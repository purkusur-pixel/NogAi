"""Formül resmini LaTeX'e çevirir

Kullanım: python kodlar/08-yazi-ayirma/yazi_formul.py [resim]
  resim: varsayılan ornek/belge.png
Kurulum: pip install openai
Gerekir: LLM_KEY, görsel okuyabilen model
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import base64
from openai import OpenAI
resim = A(1, "ornek/belge.png"); b = base64.b64encode(open(resim, "rb").read()).decode(); c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"])
print(c.chat.completions.create(model=os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=[{"role": "user", "content": [{"type": "text", "text": "Bu resimdeki formülleri LaTeX olarak yaz."}, {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b}"}}]}]).choices[0].message.content)
