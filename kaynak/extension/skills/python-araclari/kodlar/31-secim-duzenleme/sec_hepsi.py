"""Resimdeki her şeyi ayrı parçalara böler ve renklendirir

Kullanım: python kodlar/31-secim-duzenleme/sec_hepsi.py [resim]
  resim: varsayılan ornek/nesne.png
Kurulum: pip install torch torchvision timm git+https://github.com/ChaoningZhang/MobileSAM.git opencv-contrib-python numpy
Gerekir: MobileSAM
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

def sam_yukle():
    """MobileSAM modelini açar; yoksa resmî GitHub deposundan bir kez indirir (40 MB)"""
    import pathlib, urllib.request, warnings
    warnings.filterwarnings("ignore")
    from mobile_sam import sam_model_registry
    y = pathlib.Path(os.getenv("SAM_MODEL") or pathlib.Path.home() / ".cache" / "python-araclari" / "mobile_sam.pt")
    if not y.exists():
        y.parent.mkdir(parents=True, exist_ok=True); g = y.with_suffix(".indiriliyor"); print("Model indiriliyor (40 MB)...")
        urllib.request.urlretrieve("https://github.com/ChaoningZhang/MobileSAM/raw/master/weights/mobile_sam.pt", g); g.replace(y)
    return sam_model_registry["vit_t"](checkpoint=str(y)).eval()


import cv2, numpy as np
from mobile_sam import SamAutomaticMaskGenerator
resim = A(1, "ornek/nesne.png"); k = cv2.imread(resim); M = sorted(SamAutomaticMaskGenerator(sam_yukle(), points_per_side=int(A(2, "16"))).generate(k[..., ::-1].copy()), key=lambda m: -m["area"]); z = k.copy(); r = np.random.default_rng(1)
for i, m in enumerate(M): s = m["segmentation"]; z[s] = (z[s] * .4 + r.integers(40, 256, 3) * .6).astype(np.uint8); cv2.imwrite(f"cikti/parca_{i:03d}.png", (s * 255).astype(np.uint8))
cv2.imwrite("cikti/parcalar.png", z); print(len(M), "parça")
