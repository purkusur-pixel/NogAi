"""Küçük bir not API'si (FastAPI)

Kullanım: python kodlar/19-web/web_api.py
Kurulum: pip install fastapi uvicorn httpx
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
class Not(BaseModel): metin: str
u = FastAPI(title="Not API"); N = {}
@u.post("/notlar", status_code=201)
def ekle(n: Not): i = len(N) + 1; N[i] = n.metin; return {"id": i, "metin": n.metin}
@u.get("/notlar/{i}")
def oku(i: int):
    if i not in N: raise HTTPException(404, "Not bulunamadı")
    return {"id": i, "metin": N[i]}
if A(1, "test") == "calistir": import uvicorn; uvicorn.run(u, host="127.0.0.1", port=8000)
else: from fastapi.testclient import TestClient; t = TestClient(u); print(t.post("/notlar", json={"metin": "ilk"}).json(), t.get("/notlar/9").status_code, "| Sunucu için: calistir")
