"""Satırları kurallara göre doğrular

Kullanım: python kodlar/11-veri/veri_dogrula.py [dosya]
  dosya: varsayılan ornek/kirli.csv
Kurulum: pip install pydantic pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import pandas as pd
from pydantic import BaseModel, Field, ValidationError
class Satir(BaseModel): urun: str; adet: int = Field(gt=0, lt=1000); tutar: float = Field(ge=0, lt=100000)
dosya = A(1, "ornek/kirli.csv")
for i, r in enumerate(pd.read_csv(dosya).to_dict("records"), 2):
    try: Satir(**r)
    except ValidationError as h: print(f"Satır {i}:", "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in h.errors()))
