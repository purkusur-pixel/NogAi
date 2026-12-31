"""Proje takvimi (Gantt)

Kullanım: python kodlar/09-grafik/grafik_gantt.py
Kurulum: pip install matplotlib
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import matplotlib.pyplot as plt
from datetime import date
I = [("Plan", "2025-05-01", 5), ("Tasarım", "2025-05-05", 8), ("Kod", "2025-05-10", 15), ("Test", "2025-05-22", 6)]; f, a = plt.subplots(figsize=(9, 3))
for i, (ad, b, g) in enumerate(I): a.barh(i, g, left=date.fromisoformat(b).toordinal() - date(1970, 1, 1).toordinal(), color=f"C{i}"); a.text(date.fromisoformat(b).toordinal() - 719163 + g / 2, i, f"{g} gün", ha="center", va="center", color="w")
a.set_yticks(range(len(I)), [i[0] for i in I]); a.invert_yaxis(); a.xaxis_date(); f.tight_layout(); f.savefig("cikti/gantt.png", dpi=150)
