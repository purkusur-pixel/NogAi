"""Tıklayarak seçip düzenleyen küçük Photoshop penceresi

Kullanım: python kodlar/31-secim-duzenleme/foto_studyo.py
Kurulum: pip install torch torchvision timm git+https://github.com/ChaoningZhang/MobileSAM.git opencv-contrib-python numpy pillow psd-tools
Gerekir: MobileSAM, ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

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


# Sol tık: seçime ekle | Sağ tık: seçimden çıkar | Shift + sürükle: seçileni taşı | Ctrl+Z: geri al
import cv2, numpy as np, tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageTk
class Studyo:
    def __init__(s, yol):
        s.p = tk.Tk(); s.p.title("Foto Stüdyo"); ust = tk.Frame(s.p); ust.pack(side="left", fill="y", padx=6, pady=6)
        for ad, f in [("Aç", s.ac), ("Seçimi temizle", s.temizle), ("Seçimi ters çevir", s.ters), ("Sil ve doldur", s.sil), ("Renk değiştir", s.renk), ("Parlat", lambda: s.isik(20)), ("Karart", lambda: s.isik(-20)), ("Arkayı bulanıklaştır", s.bulanik), ("Arkayı siyah beyaz yap", s.sb), ("Arka plan resmi koy", s.arka), ("Geri al", s.geri), ("Seçileni PNG kaydet", s.png), ("PSD kaydet", s.psd), ("Resmi kaydet", s.kaydet)]: tk.Button(ust, text=ad, command=f, width=22).pack(pady=2)
        s.d = tk.Label(ust, text="", wraplength=170, justify="left"); s.d.pack(pady=8); s.t = tk.Canvas(s.p, bg="#333", highlightthickness=0); s.t.pack(side="left"); s.t.bind("<Button-1>", lambda e: s.tik(e, 1)); s.t.bind("<Button-3>", lambda e: s.tik(e, 0)); s.t.bind("<Shift-Button-1>", s.bas); s.t.bind("<Shift-ButtonRelease-1>", s.birak); s.p.bind("<Control-z>", lambda e: s.geri()); s.G, s.yer = [], None; s.yukle(yol)
    def yukle(s, yol):
        k = cv2.imdecode(np.fromfile(yol, np.uint8), 1)
        if k is None: return messagebox.showerror("Hata", "Resim açılamadı")
        s.k = k; s.G = []; s.temizle()
    def goster(s):
        z = s.k.copy(); m = s.m > 127; z[m] = (z[m] * .6 + np.array([255, 120, 0]) * .4).astype(np.uint8); cv2.drawContours(z, cv2.findContours(s.m, 0, 2)[-2], -1, (255, 255, 255), 2); s.o = min(1, 1000 / z.shape[1], 700 / z.shape[0]); s.f = ImageTk.PhotoImage(Image.fromarray(z[..., ::-1]).resize((int(z.shape[1] * s.o), int(z.shape[0] * s.o)))); s.t.config(width=s.f.width(), height=s.f.height()); s.t.delete("all"); s.t.create_image(0, 0, image=s.f, anchor="nw")
    def tik(s, e, a): s.N.append(("" if a else "!") + f"{int(e.x / s.o)},{int(e.y / s.o)}"); s.d["text"] = "Seçiliyor..."; s.p.update(); s.m = sec(s.k, ";".join(s.N)) if any(n[0] != "!" for n in s.N) else s.m; s.d["text"] = f"Seçili: %{(s.m > 127).mean() * 100:.1f}"; s.goster()
    def temizle(s): s.N = []; s.m = np.zeros(s.k.shape[:2], np.uint8); s.d["text"] = "Nesneye tıklayın"; s.goster()
    def ters(s): s.m = 255 - s.m; s.N = []; s.goster()
    def uygula(s, f, kalsin=True):
        if not s.m.any(): return messagebox.showinfo("Seçim yok", "Önce bir nesneye tıklayın")
        s.G.append((s.k.copy(), s.m.copy())); s.G = s.G[-20:]; a = cv2.GaussianBlur(s.m, (5, 5), 0)[..., None] / 255; s.k = np.clip(f(s.k.astype(float), a), 0, 255).astype(np.uint8); s.goster() if kalsin else s.temizle()
    def sil(s): s.uygula(lambda k, a: doldur(s.k, s.m).astype(float), False)
    def isik(s, n): s.uygula(lambda k, a: k + n * a)
    def sb(s): s.uygula(lambda k, a: k * a + cv2.cvtColor(cv2.cvtColor(s.k, 6), 8) * (1 - a))
    def bulanik(s): s.uygula(lambda k, a: k * a + cv2.GaussianBlur(doldur(s.k, s.m, hizli=True), (0, 0), 9) * (1 - a))
    def renk(s):
        c = colorchooser.askcolor()[0]
        if c: h = cv2.cvtColor(s.k, cv2.COLOR_BGR2HSV); h[..., :2] = cv2.cvtColor(np.uint8([[c[::-1]]]), cv2.COLOR_BGR2HSV)[0, 0, :2]; s.uygula(lambda k, a: cv2.cvtColor(h, cv2.COLOR_HSV2BGR) * a + k * (1 - a))
    def arka(s):
        y = filedialog.askopenfilename()
        if y: H, W = s.k.shape[:2]; b = cv2.imdecode(np.fromfile(y, np.uint8), 1); o = max(W / b.shape[1], H / b.shape[0]) + .001; b = cv2.resize(b, None, fx=o, fy=o)[:H, :W]; s.uygula(lambda k, a: k * a + b * (1 - a))
    def bas(s, e): s.yer = (e.x, e.y); return "break"
    def birak(s, e):
        if s.yer and s.m.any(): M = np.float32([[1, 0, (e.x - s.yer[0]) / s.o], [0, 1, (e.y - s.yer[1]) / s.o]]); b = s.k.shape[1::-1]; n = cv2.warpAffine(s.m, M, b); t = cv2.warpAffine(s.k, M, b); z = doldur(s.k, s.m); s.uygula(lambda k, a: t * (q := cv2.GaussianBlur(n, (3, 3), 0)[..., None] / 255) + z * (1 - q)); s.m = n; s.N = []; s.goster()
        s.yer = None
    def geri(s):
        if s.G: s.k, s.m = s.G.pop(); s.N = []; s.goster()
    def ac(s): y = filedialog.askopenfilename(filetypes=[("Resim", "*.jpg *.jpeg *.png *.webp *.bmp")]); y and s.yukle(y)
    def yaz(s, r, u): y = filedialog.asksaveasfilename(defaultextension=u); y and cv2.imencode(u, r)[1].tofile(y)
    def kaydet(s): s.yaz(s.k, ".png")
    def png(s): s.yaz(np.dstack([s.k, s.m]), ".png")
    def psd(s):
        from psd_tools import PSDImage
        y = filedialog.asksaveasfilename(defaultextension=".psd")
        if y: p = PSDImage.new("RGB", s.k.shape[1::-1]); katman_koy(p, Image.fromarray((doldur(s.k, s.m) if s.m.any() else s.k)[..., ::-1].copy()).convert("RGBA"), name="Arka plan"); s.m.any() and katman_koy(p, Image.fromarray(np.dstack([s.k[..., ::-1], s.m])), name="Seçilen"); p.save(y)
if __name__ == "__main__": Studyo(A(1, "ornek/manzara.jpg")).p.mainloop()
