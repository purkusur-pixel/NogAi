"""Modeli ONNX yapıp her dilde çalışır hâle getirir

Kullanım: python kodlar/12-makine-ogrenmesi/ml_onnx.py
Kurulum: pip install skl2onnx onnxruntime scikit-learn numpy
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

import numpy as np, onnxruntime as rt
from skl2onnx import to_onnx
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
X, y = load_iris(return_X_y=True); X = X.astype(np.float32); open("cikti/model.onnx", "wb").write(to_onnx(RandomForestClassifier(20).fit(X, y), X[:1]).SerializeToString()); s = rt.InferenceSession("cikti/model.onnx", providers=["CPUExecutionProvider"]); print(s.run(None, {s.get_inputs()[0].name: X[:3]})[0])
