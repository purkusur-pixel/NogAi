"""SQLite veritabanı kurup ekler ve listeler

Kullanım: python kodlar/11-veri/veri_sqlite.py
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import sqlite3
with sqlite3.connect(A(1, "cikti/notlar.db")) as b:
    b.execute("CREATE TABLE IF NOT EXISTS notlar(id INTEGER PRIMARY KEY, metin TEXT, zaman TEXT DEFAULT CURRENT_TIMESTAMP)"); b.execute("INSERT INTO notlar(metin) VALUES (?)", (A(2, "İlk not"),))
    for r in b.execute("SELECT * FROM notlar ORDER BY id DESC LIMIT 10"): print(r)
