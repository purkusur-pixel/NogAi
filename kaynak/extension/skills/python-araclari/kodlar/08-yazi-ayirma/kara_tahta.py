"""Kara tahta fotoğrafındaki soruyu okuyup adım adım çözer

Kullanım: python kodlar/08-yazi-ayirma/kara_tahta.py [resim]
  resim: varsayılan ornek/rakam.png
Kurulum: pip install openai opencv-python
Gerekir: LLM_KEY, görsel okuyabilen model
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import base64, cv2
from openai import OpenAI
resim = A(1, "ornek/rakam.png"); g = cv2.createCLAHE(3, (8, 8)).apply(cv2.imread(resim, 0)); b = base64.b64encode(cv2.imencode(".jpg", g)[1]).decode(); c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"])
print(c.chat.completions.create(model=os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=[{"role": "user", "content": [{"type": "text", "text": "Tahtadaki yazıyı önce aynen aktar, soru varsa Türkçe ve adım adım çöz."}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b}"}}]}]).choices[0].message.content)
