"""Seçilen nesneyi ve arka planı Photoshop katmanlarına ayırır (PSD)

Kullanım: python kodlar/31-secim-duzenleme/sec_psd.py [resim] [S]
  resim: varsayılan ornek/manzara.jpg
  S: varsayılan 170,10,420,330
Kurulum: pip install torch torchvision timm git+https://github.com/ChaoningZhang/MobileSAM.git opencv-contrib-python numpy psd-tools pillow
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


def katman_koy(p, im, name, **k):
    """PSD'ye katman ekler; Türkçe adlar için adı sonradan yazar"""
    l = p.create_pixel_layer(im, name="Katman", **k); l.name = name
    return l


import cv2, numpy as np
from PIL import Image
from psd_tools import PSDImage
resim = A(1, "ornek/manzara.jpg"); S = A(2, "170,10,420,330").split("|"); k = cv2.imread(resim); T = np.zeros(k.shape[:2], np.uint8); K = []  # birden çok nesne: "secim1|secim2"
for i, s in enumerate(S, 1): m = sec(k, s); T |= m; K.append((f"Nesne {i}", Image.fromarray(np.dstack([k[..., ::-1], cv2.GaussianBlur(m, (3, 3), 0)]))))
p = PSDImage.new("RGB", k.shape[1::-1]); katman_koy(p, Image.fromarray(doldur(k, T)[..., ::-1].copy()).convert("RGBA"), name="Arka plan"); [katman_koy(p, r, name=ad) for ad, r in K]; p.save("cikti/katmanli.psd"); print("Katmanlar:", [x.name for x in PSDImage.open("cikti/katmanli.psd")])
