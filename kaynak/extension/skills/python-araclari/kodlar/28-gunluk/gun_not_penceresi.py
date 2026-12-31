"""Masaüstünde yapışkan not

Kullanım: python kodlar/28-gunluk/gun_not_penceresi.py
Gerekir: ekran
"""
import os, sys


import tkinter as tk
f = os.path.join(os.path.expanduser("~"), "yapiskan_not.txt"); p = tk.Tk(); p.title("Not"); p.geometry("260x240"); p.attributes("-topmost", True); t = tk.Text(p, bg="#fff6a8", font=("Segoe UI", 12), wrap="word"); t.pack(fill="both", expand=True)
if os.path.exists(f): t.insert("1.0", open(f, encoding="utf-8").read())
def kapat(): open(f, "w", encoding="utf-8").write(t.get("1.0", "end-1c")); p.destroy()
p.protocol("WM_DELETE_WINDOW", kapat); p.mainloop()
