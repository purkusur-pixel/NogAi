"""Nesneden beyaz kenarlı çıkartma (sticker) yapar

Kullanım: python kodlar/31-secim-duzenleme/sec_cikartma.py [resim] [secim] [kalin]
  resim: varsayılan ornek/manzara.jpg
  secim: varsayılan 170,10,420,330
  kalin: varsayılan 10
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


_SAM = {}


def sec(k, secim, boy="oto"):
    """BGR resimde seçim yapar, 0-255 maske döndürür. boy: oto, kucuk, orta, buyuk"""
    import cv2, numpy as np
    if os.path.exists(secim):
        return cv2.resize(cv2.imread(secim, 0), k.shape[1::-1])
    if "tahmin" not in _SAM:
        m = sam_yukle(); from mobile_sam import SamPredictor; _SAM["tahmin"] = SamPredictor(m)
    t = _SAM["tahmin"]; iz = hash(k.tobytes())
    if _SAM.get("iz") != iz:  # aynı resimde yeniden hesaplama
        t.set_image(k[..., ::-1].copy()); _SAM["iz"] = iz
    P = [[float(v) for v in s.lstrip("!").split(",")] for s in secim.split(";")]
    if len(P[0]) == 4:
        M, puan, _ = t.predict(box=np.array(P[0]))
    else:
        M, puan, _ = t.predict(np.array(P), np.array([0 if s.startswith("!") else 1 for s in secim.split(";")]))
    i = int(puan.argmax()) if boy == "oto" else int(M.sum((1, 2)).argsort()[{"kucuk": 0, "orta": 1, "buyuk": 2}[boy]])
    m = (M[i] * 255).astype(np.uint8); c = np.ones((5, 5), np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, c), cv2.MORPH_CLOSE, c); n, e, s, _ = cv2.connectedComponentsWithStats(m)
    if n > 2: m[np.isin(e, [j for j in range(1, n) if s[j, 4] < .02 * s[1:, 4].max()])] = 0  # küçük lekeleri at
    return m


import cv2, numpy as np
resim = A(1, "ornek/manzara.jpg"); secim = A(2, "170,10,420,330"); kalin = int(A(3, "10")); p = kalin + 8; k = cv2.imread(resim); m = sec(k, secim); k = cv2.copyMakeBorder(k, p, p, p, p, cv2.BORDER_REPLICATE); m = cv2.copyMakeBorder(m, p, p, p, p, 0, value=0); d = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * kalin + 1,) * 2)), (3, 3), 0); a = cv2.GaussianBlur(m, (3, 3), 0)[..., None] / 255; y, x = np.where(d > 0)
cv2.imwrite("cikti/cikartma.png", np.dstack([(k * a + 255 * (1 - a)).astype(np.uint8), d])[y.min():y.max() + 1, x.min():x.max() + 1])
