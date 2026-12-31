"""Dosya sürükle-bırak penceresi

Kullanım: python kodlar/30-kod/kod_surukle_birak.py
Kurulum: pip install tkinterdnd2
Gerekir: ekran
"""
import os, sys


from tkinterdnd2 import DND_FILES, TkinterDnD
import tkinter as tk
p = TkinterDnD.Tk(); p.title("Dosya bırak"); e = tk.Label(p, text="Dosyaları buraya bırak", width=45, height=10, bg="#eef4ff"); e.pack(); e.drop_target_register(DND_FILES); e.dnd_bind("<<Drop>>", lambda o: e.config(text="\n".join(f"{os.path.basename(d)}: {os.path.getsize(d) / 1e6:.2f} MB" for d in p.tk.splitlist(o.data)))); p.mainloop()
