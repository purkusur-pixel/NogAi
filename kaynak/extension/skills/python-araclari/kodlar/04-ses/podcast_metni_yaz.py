"""Belgeden iki kişilik podcast diyaloğu yazdırır (NotebookLM benzeri)

Kullanım: python kodlar/04-ses/podcast_metni_yaz.py [belge] [dakika]
  belge: varsayılan ornek/metin.txt
  dakika: varsayılan 3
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


belge = A(1, "ornek/metin.txt"); dakika = int(A(2, "3"))
c = sor(f"""Aşağıdaki belgeyi Ayşe ve Mehmet adlı iki sunucunun doğal sohbetine çevir. Yaklaşık {dakika * 140} kelime olsun.
Mehmet merak edip sorsun, Ayşe örneklerle anlatsın. Belgede olmayan bilgi ekleme. Her satır 'Ayşe: ' ya da 'Mehmet: ' ile başlasın, başka hiçbir şey yazma.
BELGE:\n{open(belge, encoding='utf-8').read()[:60000]}""")
s = [x.strip() for x in c.splitlines() if x.strip().startswith(("Ayşe:", "Mehmet:"))]; open("cikti/diyalog.txt", "w", encoding="utf-8").write("\n".join(s)); print(len(s), "replik")
