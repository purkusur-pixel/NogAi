"""Slaytlardan metin ve notları çeker

Kullanım: python kodlar/18-sunum/sunum_metin.py [dosya]
  dosya: varsayılan ornek/sunum.pptx
Kurulum: pip install python-pptx
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from pptx import Presentation
dosya = A(1, "ornek/sunum.pptx")
for i, s in enumerate(Presentation(dosya).slides, 1): print(f"--- Slayt {i}"); print(*[x.text_frame.text for x in s.shapes if x.has_text_frame and x.text_frame.text], sep="\n"); print("Not:", s.notes_slide.notes_text_frame.text if s.has_notes_slide else "yok")
