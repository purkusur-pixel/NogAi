"""Termal yazıcıdan fiş basar

Kullanım: python kodlar/29-donanim/don_fis_yazici.py
Kurulum: pip install python-escpos
Gerekir: USB fiş yazıcısı
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from escpos.printer import Usb
y = Usb(int(A(1, "0x04b8"), 16), int(A(2, "0x0202"), 16)); y.set(align="center", bold=True, double_height=True); y.text("ORNEK MARKET\n"); y.set(align="left"); y.text("Defter        45,50\nKalem         12,00\n----------------\nTOPLAM        57,50\n"); y.qr("https://example.com", size=6); y.cut()
