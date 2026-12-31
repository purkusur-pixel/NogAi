"""İki modeli tartıştırıp üçüncüye karar verdirir

Kullanım: python kodlar/15-dil-modeli/llm_tartistir.py [konu] [h]
  konu: varsayılan Uzaktan çalışma verimi artırır mı?
  h: varsayılan deepseek-v4.1-flash
Kurulum: pip install openai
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


konu = A(1, "Uzaktan çalışma verimi artırır mı?"); a, b, h = A(2, "deepseek-v4.1-flash"), A(3, "qwen3.8-flash-next"), A(4, "glm-5.3"); x = sor(f"'{konu}' için EVET tarafını 4 cümleyle savun.", a); y = sor(f"'{konu}' için HAYIR tarafını savun ve şuna yanıt ver:\n{x}", b); print("EVET:", x, "\n\nHAYIR:", y, "\n\nKARAR:", sor(f"Hangi taraf daha iyi kanıt sundu, neden?\nA: {x}\nB: {y}", h))
