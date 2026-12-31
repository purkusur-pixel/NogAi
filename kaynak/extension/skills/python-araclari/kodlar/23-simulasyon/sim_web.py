"""Kaydıraçlı, tarayıcıda çalışan sarkaç simülasyonu üretir

Kullanım: python kodlar/23-simulasyon/sim_web.py
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

open("cikti/simulasyon.html", "w", encoding="utf-8").write('''<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Sarkaç</title><style>body{font:16px system-ui;max-width:560px;margin:20px auto;padding:0 14px}canvas{width:100%;background:#f3f6fb;border-radius:10px}label{display:block;margin:12px 0}input{width:100%}</style>
<h1>Sarkaç</h1><canvas id="c" width="560" height="400"></canvas><label>Uzunluk <b id="lu"></b><input id="l" type="range" min="0.3" max="2.5" step="0.1" value="1.5"></label><label>Yerçekimi <b id="gu"></b><input id="g" type="range" min="1" max="25" step="0.1" value="9.8"></label><p id="t"></p>
<script>let a=1,w=0,x=c.getContext("2d");function f(){let L=+l.value,G=+g.value;for(let i=0;i<8;i++){w-=G/L*Math.sin(a)*.002;a+=w*.002}lu.textContent=L+" m";gu.textContent=G+" m/s²";t.textContent="Küçük salınım periyodu: "+(2*Math.PI*Math.sqrt(L/G)).toFixed(2)+" sn";x.clearRect(0,0,560,400);let X=280+L*140*Math.sin(a),Y=20+L*140*Math.cos(a);x.beginPath();x.moveTo(280,20);x.lineTo(X,Y);x.stroke();x.beginPath();x.arc(X,Y,18,0,7);x.fillStyle="#1f5fd0";x.fill();requestAnimationFrame(f)}f()</script></html>''')
