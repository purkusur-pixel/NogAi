"""Katmanlı düzenleyici: sürükle, sırala, saydamlık, nesne ayır, PSD kaydet

Kullanım: python kodlar/31-secim-duzenleme/katman_studyo.py
Kurulum: pip install torch torchvision timm git+https://github.com/ChaoningZhang/MobileSAM.git opencv-contrib-python numpy pillow psd-tools matplotlib
Gerekir: MobileSAM, ekran
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

def yazitipi(boy, kalin=False):
    """Türkçe harfleri destekleyen yazı tipi"""
    from matplotlib import font_manager
    from PIL import ImageFont
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if kalin else "normal")), boy)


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


def katman_al(l):
    """Katman resmini, varsa maskesini saydamlığa işleyerek verir"""
    from PIL import Image, ImageChops
    im = l.topil()
    if im is None: return None
    im = im.convert("RGBA")
    if l.has_mask() and l.mask.topil():
        m = Image.new("L", im.size, l.mask.background_color); m.paste(l.mask.topil().convert("L"), (l.mask.left - l.left, l.mask.top - l.top)); im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


# Tuvalde sürükle: seçili katmanı taşı | "Nesne ayır" sonra tıkla: nesneyi yeni katmana al
import cv2, numpy as np, tkinter as tk
from tkinter import colorchooser, filedialog, simpledialog
from PIL import Image, ImageDraw, ImageTk
class Studyo:
    def __init__(s, yol):
        s.p = tk.Tk(); s.p.title("Katman Stüdyo"); s.K = []; s.G = []; s.ayir = False; sol = tk.Frame(s.p); sol.pack(side="left", fill="y", padx=6, pady=6); s.L = tk.Listbox(sol, width=28, height=12, exportselection=False); s.L.pack(); s.L.bind("<<ListboxSelect>>", lambda e: s.kaydirici())
        s.o = tk.Scale(sol, from_=0, to=100, orient="horizontal", label="Saydamlık %", length=200); s.o.pack(); s.o.bind("<ButtonRelease-1>", lambda e: s.yap(lambda k: k.update(op=s.o.get()))); s.b = tk.Scale(sol, from_=10, to=300, orient="horizontal", label="Boyut %", length=200); s.b.set(100); s.b.pack(); s.b.bind("<ButtonRelease-1>", lambda e: s.boyut())
        for ad, f in [("PSD / resim aç", s.ac), ("Resim katmanı ekle", s.resim), ("Yazı katmanı ekle", s.yazi), ("Nesne ayır (sonra tıkla)", lambda: setattr(s, "ayir", True)), ("Göster / gizle", lambda: s.yap(lambda k: k.update(gor=not k["gor"]))), ("Yukarı", lambda: s.sira(1)), ("Aşağı", lambda: s.sira(-1)), ("Çoğalt", s.cogalt), ("Sil", s.sil), ("Geri al", s.geri), ("PSD kaydet", s.psd), ("PNG kaydet", s.png)]: tk.Button(sol, text=ad, command=f, width=24).pack(pady=1)
        s.t = tk.Canvas(s.p, bg="#444", highlightthickness=0); s.t.pack(side="left"); s.t.bind("<Button-1>", s.bas); s.t.bind("<B1-Motion>", s.surukle); s.yukle(yol)
    def yukle(s, yol):
        if yol.lower().endswith(".psd"):
            from psd_tools import PSDImage
            p = PSDImage.open(yol); s.B = p.size; s.K = [dict(ad=l.name, im=katman_al(l), x=l.left, y=l.top, op=l.opacity * 100 // 255, gor=l.visible) for l in p.descendants() if not l.is_group() and l.topil()]
        else: im = Image.open(yol).convert("RGBA"); s.B = im.size; s.K = [dict(ad="Arka plan", im=im, x=0, y=0, op=100, gor=True)]
        s.G = []; s.liste(len(s.K) - 1)
    def sakla(s): s.G.append([dict(k) for k in s.K]); s.G = s.G[-30:]
    def i(s): return len(s.K) - 1 - s.L.curselection()[0] if s.L.curselection() else len(s.K) - 1
    def liste(s, i): s.L.delete(0, "end"); [s.L.insert("end", ("● " if k["gor"] else "○ ") + k["ad"]) for k in reversed(s.K)]; s.L.selection_set(max(len(s.K) - 1 - i, 0)); s.kaydirici(); s.goster()
    def kaydirici(s): s.K and s.o.set(s.K[s.i()]["op"]); s.b.set(100)
    def birlestir(s, saydam=False):
        z = Image.new("RGBA", s.B, (0, 0, 0, 0) if saydam else (255, 255, 255, 255))
        for k in s.K:
            if k["gor"]: u = Image.new("RGBA", s.B); r = k["im"].copy(); r.putalpha(r.getchannel("A").point(lambda v: v * k["op"] // 100)); u.paste(r, (k["x"], k["y"])); z.alpha_composite(u)
        return z
    def goster(s): z = s.birlestir(); s.e = min(1, 1000 / s.B[0], 700 / s.B[1]); s.f = ImageTk.PhotoImage(z.resize((int(s.B[0] * s.e), int(s.B[1] * s.e)))); s.t.config(width=s.f.width(), height=s.f.height()); s.t.delete("all"); s.t.create_image(0, 0, image=s.f, anchor="nw")
    def yap(s, f):
        if s.K: i = s.i(); s.sakla(); f(s.K[i]); s.liste(i)
    def ekle(s, ad, im, x=20, y=20): s.sakla(); s.K.append(dict(ad=ad, im=im, x=x, y=y, op=100, gor=True)); s.liste(len(s.K) - 1)
    def resim(s): y = filedialog.askopenfilename(); y and s.ekle(os.path.basename(y), Image.open(y).convert("RGBA"))
    def yazi(s):
        m = simpledialog.askstring("Yazı", "Metin:")
        if m: c = colorchooser.askcolor("#ffffff")[1] or "#ffffff"; f = yazitipi(48, True); b = f.getbbox(m); im = Image.new("RGBA", (b[2] + 8, b[3] + 8)); ImageDraw.Draw(im).text((4, 4), m, font=f, fill=c); s.ekle(m, im)
    def boyut(s): o = s.b.get() / 100; s.yap(lambda k: k.update(im=k["im"].resize((max(1, int(k["im"].width * o)), max(1, int(k["im"].height * o))))))
    def sira(s, d):
        i = s.i()
        if 0 <= i + d < len(s.K): s.sakla(); s.K[i], s.K[i + d] = s.K[i + d], s.K[i]; s.liste(i + d)
    def cogalt(s): k = s.K[s.i()]; s.ekle(k["ad"] + " kopya", k["im"], k["x"] + 20, k["y"] + 20)
    def sil(s): len(s.K) > 1 and (i := s.i(), s.sakla(), s.K.pop(i), s.liste(max(i - 1, 0)))
    def geri(s): s.G and (setattr(s, "K", s.G.pop()), s.liste(len(s.K) - 1))
    def bas(s, e):
        s.y0 = (e.x, e.y); s.sakla()
        if s.ayir:
            s.ayir = False; k = s.K[i := s.i()]; r = np.array(k["im"]); b = r[..., 2::-1].copy(); x, y = int(e.x / s.e) - k["x"], int(e.y / s.e) - k["y"]
            if 0 <= x < b.shape[1] and 0 <= y < b.shape[0]: m = np.minimum(sec(b, f"{x},{y}"), r[..., 3]); n = r.copy(); n[..., 3] = m; k["im"] = Image.fromarray(np.dstack([doldur(b, m)[..., ::-1], r[..., 3]])); s.K.insert(i + 1, dict(ad="Nesne", im=Image.fromarray(n), x=k["x"], y=k["y"], op=100, gor=True)); s.liste(i + 1)
            s.y0 = None
    def surukle(s, e):
        if s.y0: k = s.K[s.i()]; dx, dy = round((e.x - s.y0[0]) / s.e), round((e.y - s.y0[1]) / s.e); k["x"] += dx; k["y"] += dy; s.y0 = (e.x, e.y); s.goster()
    def ac(s): y = filedialog.askopenfilename(filetypes=[("PSD ve resim", "*.psd *.png *.jpg *.jpeg *.webp")]); y and s.yukle(y)
    def psd(s, y=None):
        from psd_tools import PSDImage
        y = y or filedialog.asksaveasfilename(defaultextension=".psd")
        if y:
            p = PSDImage.new("RGB", s.B)
            for k in s.K: l = katman_koy(p, k["im"], name=k["ad"], left=k["x"], top=k["y"], opacity=round(k["op"] * 2.55)); l.visible = k["gor"]
            p.save(y)
    def png(s): y = filedialog.asksaveasfilename(defaultextension=".png"); y and s.birlestir(True).save(y)
if __name__ == "__main__": Studyo(A(1, "ornek/katmanli.psd")).p.mainloop()
