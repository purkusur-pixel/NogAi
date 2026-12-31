"""Resimdeki yazıyı çevirip aynı yere yazar

Kullanım: python kodlar/08-yazi-ayirma/yazi_yerinde_cevir.py [resim] [dil]
  resim: varsayılan ornek/belge.png
  dil: varsayılan İngilizce
Kurulum: pip install pytesseract pillow openai matplotlib
Gerekir: Tesseract, LLM_KEY
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


def sor(istem, model=None):
    """OpenAI uyumlu bir dil modeline sorar. LLM_KEY gerekli; LLM_URL ve LLM_MODEL isteğe bağlı."""
    from openai import OpenAI
    c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"])
    y = c.chat.completions.create(model=model or os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=[{"role": "user", "content": istem}])
    return y.choices[0].message.content


import pytesseract
from PIL import Image, ImageDraw
resim = A(1, "ornek/belge.png"); dil = A(2, "İngilizce"); im = Image.open(resim).convert("RGB"); d = ImageDraw.Draw(im); v = pytesseract.image_to_data(im, lang="tur", output_type=pytesseract.Output.DICT); S = {}
for i, t in enumerate(v["text"]):
    if t.strip() and float(v["conf"][i]) > 40: S.setdefault((v["block_num"][i], v["par_num"][i], v["line_num"][i]), []).append(i)
for r in S.values():
    x = min(v["left"][i] for i in r); y = min(v["top"][i] for i in r); x2 = max(v["left"][i] + v["width"][i] for i in r); y2 = max(v["top"][i] + v["height"][i] for i in r)
    c = sor(f"{dil} diline çevir, yalnızca çeviriyi yaz: " + " ".join(v["text"][i] for i in r)).strip(); b = max(int((y2 - y) * .8), 8); f = yazitipi(b)
    while f.getlength(c) > (x2 - x) * 1.15 and b > 8: b -= 1; f = yazitipi(b)
    d.rectangle((x - 3, y - 3, x2 + 3, y2 + 3), fill=im.getpixel((max(x - 6, 0), y))); d.text((x, y), c, font=f, fill="black")
im.save("cikti/cevrilmis.png")
