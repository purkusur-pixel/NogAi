"""Masaüstü bildirimi gösterir

Kullanım: python kodlar/02-ekran/bildirim.py
Kurulum: pip install plyer
Gerekir: ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from plyer import notification
notification.notify(title=A(1, "Hatırlatma"), message=A(2, "Mola zamanı"), timeout=8)
