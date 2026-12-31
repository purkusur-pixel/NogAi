"""Bir fonksiyonu web arayüzüne dönüştürür

Kullanım: python kodlar/30-kod/kod_arayuz.py
Kurulum: pip install gradio
Gerekir: tarayıcı
"""
import os, sys


import gradio as gr
def isle(metin, buyuk): return (metin.replace("i", "İ").replace("ı", "I").upper() if buyuk else metin), len(metin.split())
gr.Interface(isle, [gr.Textbox(label="Metin", lines=5), gr.Checkbox(label="Büyük harf")], [gr.Textbox(label="Sonuç"), gr.Number(label="Kelime")], title="Metin aracı").launch()
