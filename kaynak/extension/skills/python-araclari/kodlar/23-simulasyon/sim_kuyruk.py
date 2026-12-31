"""Banka gişesinde bekleme süresi

Kullanım: python kodlar/23-simulasyon/sim_kuyruk.py
Kurulum: pip install simpy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import random, simpy
random.seed(1)
for g in range(1, 5):
    B = []; e = simpy.Environment(); k = simpy.Resource(e, g)
    def m():
        t = e.now
        with k.request() as i: yield i; B.append(e.now - t); yield e.timeout(random.expovariate(1 / float(A(2, "5"))))
    def u():
        while True: yield e.timeout(random.expovariate(1 / float(A(1, "3")))); e.process(m())
    e.process(u()); e.run(480); print(f"{g} gişe: ortalama bekleme {sum(B) / len(B):.1f} dk")
