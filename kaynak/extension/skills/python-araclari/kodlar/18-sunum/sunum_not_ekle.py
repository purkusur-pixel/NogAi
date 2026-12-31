"""Slaytlara konuşmacı notu yazar

Kullanım: python kodlar/18-sunum/sunum_not_ekle.py [dosya]
  dosya: varsayılan ornek/sunum.pptx
Kurulum: pip install python-pptx openai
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


from pptx import Presentation
dosya = A(1, "ornek/sunum.pptx"); p = Presentation(dosya)
for s in p.slides: s.notes_slide.notes_text_frame.text = sor("Bu slayt için 3 cümlelik doğal bir konuşma metni yaz, slaytta olmayan bilgi ekleme:\n" + "\n".join(x.text_frame.text for x in s.shapes if x.has_text_frame))
p.save("cikti/notlu.pptx")
