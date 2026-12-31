"""Projede kullanılan paketleri bulup requirements yazar

Kullanım: python kodlar/30-kod/kod_bagimlilik.py [klasor]
  klasor: varsayılan kodlar
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import ast
klasor = A(1, "kodlar"); P = set()
for k, _, f in os.walk(klasor):
    for d in f:
        if d.endswith(".py"):
            for n in ast.walk(ast.parse(open(os.path.join(k, d), encoding="utf-8").read())):
                if isinstance(n, ast.Import): P |= {a.name.split(".")[0] for a in n.names}
                elif isinstance(n, ast.ImportFrom) and n.module and not n.level: P.add(n.module.split(".")[0])
C = {"cv2": "opencv-contrib-python", "PIL": "pillow", "sklearn": "scikit-learn", "bs4": "beautifulsoup4", "docx": "python-docx", "pptx": "python-pptx", "skimage": "scikit-image", "stl": "numpy-stl", "fitz": "pymupdf", "imblearn": "imbalanced-learn", "yaml": "pyyaml", "serial": "pyserial", "dateutil": "python-dateutil", "bidi": "python-bidi", "barcode": "python-barcode", "zxingcpp": "zxing-cpp"}; L = sorted({C.get(p, p) for p in P - set(sys.stdlib_module_names)}); open("cikti/requirements.txt", "w").write("\n".join(L)); print(len(L), "paket:", ", ".join(L[:15]), "...")
