"""Videoda seçilen nesneyi kare kare takip edip arkasını siyah beyaz yapar

Kullanım: python kodlar/31-secim-duzenleme/sec_video.py [video] [secim] [sinir]
  video: varsayılan ornek/video2.mp4
  secim: varsayılan 308,180
  sinir: varsayılan 25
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
video = A(1, "ornek/video2.mp4"); secim = A(2, "308,180"); sinir = int(A(3, "25")); v = cv2.VideoCapture(video); w = None; i = 0
while i < sinir:
    ok, k = v.read()
    if not ok: break
    m = sec(k, secim); y, x = np.where(m > 127)
    if len(x) < 30: print("Nesne kayboldu, kare", i); break
    p = 12; secim = f"{max(x.min() - p, 0)},{max(y.min() - p, 0)},{min(x.max() + p, k.shape[1] - 1)},{min(y.max() + p, k.shape[0] - 1)}"
    w = w or cv2.VideoWriter("cikti/sec_video.mp4", cv2.VideoWriter_fourcc(*"mp4v"), v.get(5) or 25, k.shape[1::-1]); z = cv2.cvtColor(cv2.cvtColor(k, 6), 8); z[m > 127] = k[m > 127]; w.write(z); i += 1
if w: w.release()
print(i, "kare işlendi (ekran kartı yoksa yavaştır)")
