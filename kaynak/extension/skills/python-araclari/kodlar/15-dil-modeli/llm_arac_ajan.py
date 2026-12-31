"""Hesap makinesi aracını kendi çağıran ajan

Kullanım: python kodlar/15-dil-modeli/llm_arac_ajan.py
Kurulum: pip install openai
Gerekir: LLM_KEY
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import ast, json, operator as o
from openai import OpenAI
I = {ast.Add: o.add, ast.Sub: o.sub, ast.Mult: o.mul, ast.Div: o.truediv, ast.USub: o.neg}
def hesapla(n): n = n.body if isinstance(n, ast.Expression) else n; return n.value if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) else I[type(n.op)](*([hesapla(n.operand)] if isinstance(n, ast.UnaryOp) else [hesapla(n.left), hesapla(n.right)]))
c = OpenAI(base_url=os.getenv("LLM_URL", "https://evren-llmapi.ssyz.org.tr/v1"), api_key=os.environ["LLM_KEY"]); T = [{"type": "function", "function": {"name": "hesapla", "description": "Dört işlem yapar", "parameters": {"type": "object", "properties": {"ifade": {"type": "string"}}, "required": ["ifade"]}}}]; M = [{"role": "user", "content": A(1, "2 artı 3 çarpı 4 kaç?")}]
for _ in range(5):
    y = c.chat.completions.create(model=os.getenv("LLM_MODEL", "deepseek-v4.1-flash"), messages=M, tools=T).choices[0].message
    if not y.tool_calls: print(y.content); break
    M.append(y.model_dump(exclude_none=True))
    for t in y.tool_calls: s = hesapla(ast.parse(json.loads(t.function.arguments)["ifade"], mode="eval")); print("Araç sonucu:", s); M.append({"role": "tool", "tool_call_id": t.id, "content": str(s)})
