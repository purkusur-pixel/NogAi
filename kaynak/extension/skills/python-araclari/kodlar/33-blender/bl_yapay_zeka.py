"""Tarif edilen sahne için Blender betiği yazdırır (çalıştırmaz)

Kullanım: python kodlar/33-blender/bl_yapay_zeka.py [tarif]
  tarif: varsayılan Ahşap masa üstünde kırmızı elma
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


import ast, re
tarif = A(1, "Ahşap masa üstünde kırmızı elma"); y = sor(f"Blender 4.2 ve üstünde çalışan, yalnızca bpy ve math kullanan tek dosyalık Python betiği yaz. Dosya silme, ağ ve işletim sistemi komutu kullanma. Önce sahneyi temizle, ışık ve kamera ekle. Yalnızca kod ver. SAHNE: {tarif}"); k = re.search(r"```(?:python)?\n(.*?)```", y, re.S); k = k[1] if k else y; open("cikti/sahne.py", "w", encoding="utf-8").write(k)
try: I = {a.name.split(".")[0] for n in ast.walk(ast.parse(k)) if isinstance(n, ast.Import) for a in n.names} | {(n.module or "").split(".")[0] for n in ast.walk(ast.parse(k)) if isinstance(n, ast.ImportFrom)}; print("Uyarı, beklenmeyen modüller:" if I - {"bpy", "math", "random", "mathutils", "bmesh"} else "Modüller:", sorted(I))
except SyntaxError as h: print("Kod hatalı, yeniden deneyin:", h)
print("cikti/sahne.py dosyasını okuyun, sonra Blender'ın Scripting sekmesinde açıp çalıştırın")
