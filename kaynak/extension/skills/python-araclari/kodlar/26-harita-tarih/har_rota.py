"""Birden çok durağı en kısa sırayla dizer

Kullanım: python kodlar/26-harita-tarih/har_rota.py
Kurulum: pip install ortools geopy
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from geopy.distance import geodesic
from ortools.constraint_solver import pywrapcp, routing_enums_pb2 as R
N = [n.split(":") for n in A(1, "Depo:39.93:32.85;A:39.97:32.80;B:39.88:32.90;C:39.95:32.95;D:39.90:32.78").split(";")]; K = [(float(e), float(b)) for _, e, b in N]; D = [[int(geodesic(a, b).m) for b in K] for a in K]; y = pywrapcp.RoutingIndexManager(len(N), 1, 0); m = pywrapcp.RoutingModel(y); m.SetArcCostEvaluatorOfAllVehicles(m.RegisterTransitCallback(lambda a, b: D[y.IndexToNode(a)][y.IndexToNode(b)])); s = m.Solve(); i = m.Start(0); t = []
while not m.IsEnd(i): t.append(N[y.IndexToNode(i)][0]); i = s.Value(m.NextVar(i))
print(" -> ".join(t + [N[0][0]]), f"{s.ObjectiveValue() / 1000:.1f} km")
