"""Kurallarla arıza teşhisi yapan uzman sistem

Kullanım: python kodlar/14-kucuk-ai/ai_uzman_sistem.py [B]
  B: varsayılan açılmıyor,ışık yok
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

B = set(A(1, "açılmıyor,ışık yok").split(",")); K = [({"açılmıyor", "ışık yok"}, "güç sorunu"), ({"güç sorunu"}, "Öneri: adaptörü ve prizi kontrol edin"), ({"açılmıyor", "ışık var"}, "Öneri: ekran bağlantısını kontrol edin"), ({"yavaş", "disk dolu"}, "Öneri: diskte yer açın")]; yeni = True
while yeni:
    yeni = False
    for k, s in K:
        if k <= B and s not in B: B.add(s); yeni = True; print(" + ".join(sorted(k)), "=>", s)
