"""Nesneyi başka yere taşır, büyütür veya küçültür

Kullanım: python kodlar/31-secim-duzenleme/sec_tasi.py [resim] [secim] [dx] [dy] [o]
  resim: varsayılan ornek/nesne.png
  secim: varsayılan 36,56
  dx: varsayılan 150
  dy: varsayılan 60
  o: varsayılan 1.5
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


def doldur(k, m, hizli=False):
    """Maskeli yeri çevredeki dokuyla doldurur"""
    import cv2, numpy as np
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    cevre = (cv2.dilate(m, np.ones((31, 31), np.uint8)) > 0) & (m == 0); g = cv2.cvtColor(k, cv2.COLOR_BGR2GRAY)
    doku = np.median(np.abs(cv2.Laplacian(cv2.GaussianBlur(g, (3, 3), 0), cv2.CV_32F))[cevre]) if cevre.any() else 0
    if not hizli and hasattr(cv2, "xphoto") and (doku > 5 or (m > 0).mean() > .05):  # dokulu zemin: çevreden parça kopyala
        z = np.zeros_like(k); cv2.xphoto.inpaint(cv2.cvtColor(k, cv2.COLOR_BGR2Lab), 255 - m, z, cv2.xphoto.INPAINT_SHIFTMAP)
        return cv2.cvtColor(z, cv2.COLOR_Lab2BGR)
    return cv2.inpaint(k, m, 7, cv2.INPAINT_TELEA)


import cv2, numpy as np
resim = A(1, "ornek/nesne.png"); secim = A(2, "36,56"); dx = int(A(3, "150")); dy = int(A(4, "60")); o = float(A(5, "1.5")); k = cv2.imread(resim); m = sec(k, secim); y, x = np.where(m > 127); cx, cy = x.mean(), y.mean(); M = np.float32([[o, 0, cx + dx - o * cx], [0, o, cy + dy - o * cy]]); b = k.shape[1::-1]
n = cv2.GaussianBlur(cv2.warpAffine(m, M, b), (3, 3), 0)[..., None] / 255; cv2.imwrite("cikti/tasinmis.png", (cv2.warpAffine(k, M, b) * n + doldur(k, m) * (1 - n)).astype(np.uint8))
