"""Düz çizgi film karakterleri: insan, insan gibi duran hayvan ve kuş. Birim: yetişkin yaklaşık 9 birim, sahnede ölçeklenir."""
import math

from cizgi import dik, elips, kapsul, ton, yumusak
from oyun import Oyun, kol_coz, yum

HAYVAN = {  # ana renk, açık renk (ağız çevresi, karın), kulak, burun, kuyruk
    "kedi": ("#e8933f", "#fbe6c6", "sivri", "#d9707a", "uzun"), "kopek": ("#b9814e", "#f3dfc0", "sarkik", "#2a1d18", "kisa"),
    "tilki": ("#e2672a", "#fff1df", "sivri", "#2a1d18", "kabarik"), "ayi": ("#8a5a38", "#d8b48a", "yuvarlak", "#2a1d18", "ponpon"),
    "tavsan": ("#cfc6bd", "#ffffff", "uzun", "#e08a92", "ponpon"), "koyun": ("#f4efe6", "#e8cdb0", "yan", "#8a5a4a", "ponpon"),
    "inek": ("#f6f1ea", "#f0b9a8", "yan", "#b8706a", "ince"), "esek": ("#9a938d", "#e9e2d8", "uzun", "#5c5450", "ince"),
    "porsuk": ("#6e6a6a", "#f7f3ec", "yuvarlak", "#1d1716", "kisa"), "fare": ("#a9a3a5", "#f0dcd8", "yuvarlak", "#e08a92", "ince"),
    "aslan": ("#e3a94a", "#fbe6c0", "yuvarlak", "#6b3a22", "ince"), "domuz": ("#f2a5a5", "#f7c1be", "sivri", "#e08585", "kisa"),
    "kurt": ("#7f8793", "#e8e8ea", "sivri", "#1f1a1c", "kabarik")}
KUS = {"muhabbet": ("#6cc24a", "#ffe04d", "#f0a030"), "karga": ("#2b2b33", "#4a4a56", "#3a3a40"), "serce": ("#a8754a", "#f1dfc6", "#e0a040"), "tavuk": ("#fbf5ea", "#ffffff", "#f2a72e"),
       "baykus": ("#8d6a4a", "#e9d3ad", "#e0a040"), "papagan": ("#e23b3b", "#ffd447", "#f3e6d0"), "guvercin": ("#9aa7b8", "#d6dde6", "#e59a7a"), "civciv": ("#ffd84a", "#fff0a0", "#f28c28")}
TUR = ("insan", *HAYVAN, *KUS)
SAPKA = ("yok", "kasket", "postaci", "asci", "basortusu", "hasir", "takke", "bere", "tac", "kavuk")
SAC = ("kisa", "uzun", "topuz", "kivircik", "orgu", "kel")
KIYAFET = ("gomlek", "tisort", "kazak", "hirka", "elbise", "ceket", "cubbe", "ciplak")
KAPAK = {"uzgun": (0.5, -0.32), "kizgin": (0.38, 0.5), "dusunceli": (0.42, 0.0), "uykulu": (-0.45, -0.1)}   # kesim yüksekliği, dışa doğru eğim
R = 2.1                                                  # kafa yarıçapı


class Tip:
    def __init__(self, c, p, x=0.0, y=-5.0, boy=1.0, kat=0, sure=5.0, tohum=0):
        """c: Cizer, p: karakter tarifi, x/y: ayağın yeri (dünya birimi), boy: ölçek."""
        self.c, self.p = c, p
        self.olcek = 0.72 * boy * {"cocuk": 0.72, "bebek": 0.5}.get(p.get("yas"), 1.0)
        self.kus = p["tur"] in KUS
        if self.kus:
            self.olcek *= 0.8
        self.yer = (x, y)
        self.kok = c.bos(p["ad"], None, x, y, kat * 100)
        self.kok.scale = (self.olcek, 1, self.olcek)
        self.golge = c.hale(x, y - 0.03, 1, "#000000", 0.5, None, kat * 100 - 20, "Gölge")
        self.oyun = Oyun(p, sure, tohum)
        self.agizlar, self.kaslar, self.kapak = {}, [], []
        self.duygular = {p.get("duygu", "notr")} | {self.oyun.durum(i / 12)["duygu"] for i in range(int(sure * 12) + 2)}
        (self._kus if self.kus else self._insan)()

    # ------------------------------------------------------------------ insan ve ayakta hayvan
    def _insan(self):
        c, p, k = self.c, self.p, self.kok
        hay = HAYVAN.get(p["tur"])
        cocuk = p.get("yas") in ("cocuk", "bebek")
        ten = p.get("ten") or (hay[0] if hay else "#f2c39b")
        self.ten = ten
        ust, alt, ayk = p.get("ust_renk") or "#4a90c2", p.get("alt_renk") or "#3d4a66", p.get("ayakkabi_renk") or "#5a3a28"
        ky = p.get("kiyafet") or "tisort"
        sis = {"zayif": 0.84, "normal": 1.0, "kilolu": 1.25}.get(p.get("kilo", "normal"), 1.0)
        B, G = (1.5, 2.3) if cocuk else (1.95, 3.0)      # bacak, gövde boyu
        self.B, self.G = B, G
        etek = ky in ("elbise", "cubbe") or p.get("alt") == "etek"
        self.gov = go = c.bos("Gövde", k, 0, B)
        # bacaklar
        self.bacak = {}
        for s, a in ((-1, "L"), (1, "R")):
            h = c.bos("Kalça " + a, k, s * 0.55 * sis, B + 0.15, 10 + s)
            u = B / 2
            r = 0.42 * (1.1 if sis > 1 else 1)
            br = ten if p.get("alt") == "sort" or etek else alt
            c.sekil(kapsul(0, 0, r, 0, -u, r * 0.92), alt if p.get("alt") == "sort" else br, h, 1, "Uyluk", kz=-2)
            d = c.bos("Diz " + a, h, 0, -u, 0)
            c.sekil(kapsul(0, 0, r * 0.92, 0, -u + 0.2, r * 0.8), br, d, 1.2, "Baldır", kz=-2)
            ay = [(-0.42, -0.02), (-0.46, 0.3), (-0.2, 0.52), (0.25, 0.5), (0.62, 0.3), (0.72, 0.02), (0.6, -0.12), (-0.3, -0.12)]
            ayak = c.bos("Ayak " + a, d, 0, -u, 1)
            c.sekil(yumusak([(x * s, y) for x, y in ay]), ten if hay and p.get("kiyafet") == "ciplak" else ayk, ayak, 2, "Ayakkabı")
            self.bacak[a] = (h, d, ayak, u)
        # kuyruk
        if hay:
            self.kuyruk = q = c.bos("Kuyruk", go, 0.8, 0.5, 3)
            n = {"uzun": [(0, 0), (1.3, 0.1), (1.9, 1.2), (1.6, 2.3)], "ince": [(0, 0), (1.2, -0.2), (1.6, -1.2)], "kisa": [(0, 0), (0.9, 0.5)], "ponpon": [(0.5, 0.2), (0.7, 0.25)]}.get(hay[4])
            g = {"uzun": 0.24, "ince": 0.12, "kisa": 0.26, "ponpon": 0.5}.get(hay[4])
            if hay[4] == "kabarik":
                c.sekil(yumusak([(-0.1, 0.15), (0.9, -0.4), (2.0, 0.1), (2.65, 1.5), (2.3, 3.1), (1.45, 2.4), (1.2, 1.4), (0.6, 0.8)]), ten, q, 0.5, "Kuyruk")
                c.sekil(yumusak([(2.6, 1.9), (2.3, 3.05), (1.5, 2.4), (1.75, 2.15), (2.0, 2.3), (2.25, 1.95)]), hay[1], q, 1, "Kuyruk ucu", kontur=False)
            else:
                y = yumusak(n, False)
                c.cizgi(y, None, g + c.w, q, 0, "Kuyruk kontur")
                c.cizgi(y, c.pal(ten), g, q, 0.5, "Kuyruk")
            if hay[4] == "ince":
                c.sekil(elips(*n[-1], g * 2), ton(ten, 0.55), q, 1, "Kuyruk ucu")
        # gövde
        w1, w2 = 1.12 * sis ** 0.6, 1.42 * sis
        ta = -0.95 if etek and ky != "elbise" else -0.6 if etek else -0.12
        if ky == "cubbe":
            ta = -B + 0.45
        gn = [(-w1 * 0.55, G), (-w1, G - 0.35), (-w2 * 0.98, G * 0.45), (-w2 * (1.18 if etek else 1), 0.15 if not etek else ta + 0.3), (-w2 * (1.1 if etek else 0.8), ta), (0, ta - 0.12),
              (w2 * (1.1 if etek else 0.8), ta), (w2 * (1.18 if etek else 1), 0.15 if not etek else ta + 0.3), (w2 * 0.98, G * 0.45), (w1, G - 0.35), (w1 * 0.55, G)]
        gr = ten if ky == "ciplak" else ust
        c.sekil(yumusak(gn), gr, go, 20, "Gövde")
        if ky == "ciplak" and hay:
            c.sekil(elips(0, G * 0.42, w2 * 0.66, G * 0.42), hay[1], go, 21, "Karın", kontur=False)
        ince = c.w * 0.6
        if ky in ("gomlek", "ceket", "hirka", "cubbe"):
            ic = p.get("ic_renk") or {"gomlek": ust, "ceket": "#ffffff", "hirka": "#f4ead6", "cubbe": "#efe6d2"}[ky]
            if ky != "gomlek":
                c.sekil([(-0.42, G - 0.02), (-0.3, G * 0.5), (-0.38, ta + 0.02), (0.38, ta + 0.02), (0.3, G * 0.5), (0.42, G - 0.02)], ic, go, 21.6, "İç giysi", w=ince)
            else:
                c.cizgi([(0, G - 0.3), (0, ta)], None, ince, go, 21.6, "Pat")
            for i in range(3):
                c.sekil(elips(0.02 if ky == "gomlek" else 0.52, G * (0.22 + 0.2 * i), 0.085), ton(ust, 0.6), go, 22, "Düğme", kontur=False)
        if ky in ("gomlek", "tisort", "ceket"):
            for s in (-1, 1):
                c.sekil([(0, G - 0.62), (s * 0.62, G - 0.32), (s * 0.5, G + 0.05), (0, G - 0.1)], ton(ust, 1.25) if ky != "tisort" else ton(ust, 0.8), go, 23, "Yaka", w=ince)
        if ky == "kazak":
            c.sekil(dik(0, G - 0.42, 1.25, 0.5, 0.22), ton(ust, 0.86), go, 23, "Yaka", w=ince)
            c.sekil(dik(0, ta - 0.1, w2 * 1.7, 0.34, 0.15), ton(ust, 0.86), go, 22, "Bel lastiği", w=ince)
        if p.get("onluk"):
            o = p.get("onluk_renk") or "#f7f3ea"
            c.sekil(yumusak([(-w2 * 0.62, G * 0.62), (0, G * 0.64), (w2 * 0.62, G * 0.62), (w2 * 0.86, ta + 0.5), (w2 * 0.7, ta - 0.02), (0, ta - 0.1), (-w2 * 0.7, ta - 0.02), (-w2 * 0.86, ta + 0.5)]), o, go, 24, "Önlük", w=ince)
            for s in (-1, 1):
                c.cizgi([(s * w2 * 0.56, G * 0.62), (s * 0.45, G - 0.05)], c.pal(o), 0.1, go, 23.5, "Askı")
            c.sekil(dik(0, ta + 0.35, w2 * 0.8, 0.75, 0.15), ton(o, 0.93), go, 24.5, "Cep", w=ince * 0.8)
        if p.get("canta"):
            r = p.get("canta_renk") or "#a5622e"
            c.cizgi([(-w1 * 0.7, G - 0.2), (w2 * 0.98, 0.7)], None, 0.17 + c.w * 0.8, go, 25, "Çanta kayışı kontur")
            c.cizgi([(-w1 * 0.7, G - 0.2), (w2 * 0.98, 0.7)], c.pal(ton(r, 0.8)), 0.17, go, 25.5, "Çanta kayışı")
            c.sekil(dik(w2 * 0.98, -0.35, 1.5, 1.2, 0.2), r, go, 26, "Çanta")
            c.sekil(yumusak([(w2 * 0.98 - 0.75, 0.85), (w2 * 0.98 + 0.75, 0.85), (w2 * 0.98 + 0.5, 0.25), (w2 * 0.98, 0.1), (w2 * 0.98 - 0.5, 0.25)]), ton(r, 1.15), go, 27, "Kapak", w=ince)
        # kollar
        self.kol = {}
        kr = ten if ky == "ciplak" else ust
        a, b = (1.0, 0.95) if cocuk else (1.28, 1.22)
        self.kolboy = (a, b)
        for s, ad in ((-1, "L"), (1, "R")):
            o = c.bos("Omuz " + ad, go, s * w1 * 0.93, G - 0.55, 70)
            c.sekil(kapsul(0, 0, 0.42, 0, -a, 0.36), kr, o, 1, "Üst kol", kz=-1)
            d = c.bos("Dirsek " + ad, o, 0, -a)
            kisa = ky == "tisort"
            c.sekil(kapsul(0, 0, 0.36 if not kisa else 0.27, 0, -b + 0.25, 0.33 if not kisa else 0.24), ten if kisa else kr, d, 1.2 if not kisa else 0.6, "Ön kol", kz=-1)
            e = c.bos("El " + ad, d, 0, -b, 3)
            c.sekil(elips(0, -0.1, 0.36, 0.4, 24), ten, e, 1, "El", kz=-1.5)
            c.sekil(kapsul(-s * 0.2, -0.02, 0.13, -s * 0.42, 0.12, 0.11), ten, e, 1.1, "Başparmak", kz=-1.5)
            if not kisa and ky != "ciplak":
                c.sekil(dik(0, -b + 0.06, 0.78, 0.26, 0.1), ton(kr, 0.88), d, 2, "Manşet", w=ince)
            self.kol[ad] = (o, d, e, s)
        self._kafa(hay, G)

    def _kafa(self, hay, G):
        c, p, go = self.c, self.p, self.gov
        ten, ince = self.ten, self.c.w * 0.65
        self.kafa = ka = c.bos("Kafa", go, 0, G - 0.15, 40)
        self.my = my = R * 0.92                          # kafa merkezi, boyundan yukarı
        yuv = p.get("yuz", "yuvarlak")
        gen = {"yuvarlak": 1.0, "uzun": 0.88, "genis": 1.12}.get(yuv, 1.0)
        rx, ry = R * 1.03 * gen, R * (0.98 if yuv != "uzun" else 1.08)
        self.rx, self.ry = rx, ry
        kn = [(rx * math.cos(t) * (1.0 + 0.05 * max(0, -math.sin(t))), my + ry * math.sin(t)) for t in (2 * math.pi * i / 64 for i in range(64))]
        srenk = p.get("sac_renk") or ("#e9e6e1" if p.get("yas") == "yasli" else "#4a2c1a")
        sap = p.get("sapka") or "yok"
        sac = p.get("sac") or ("kisa" if p.get("cinsiyet") != "kadin" else "uzun")
        if hay:
            self._kulak(hay, ka, my, rx, ry)
        elif sap != "basortusu":
            if sac == "uzun":
                c.sekil(yumusak([(-rx * 1.1, my + 0.3), (-rx * 0.7, my + ry * 1.02), (rx * 0.7, my + ry * 1.02), (rx * 1.1, my + 0.3), (rx * 1.2, my - ry * 0.7), (rx * 0.95, my - ry * 1.25), (0, my - ry * 1.05),
                                 (-rx * 0.95, my - ry * 1.25), (-rx * 1.2, my - ry * 0.7)]), srenk, ka, -8, "Arka saç")
            if sac == "topuz":
                c.sekil(elips(0, my + ry * 1.18, 0.75, 0.68), srenk, ka, -8, "Topuz")
            if sac == "orgu":
                for s in (-1, 1):
                    for i in range(4):
                        c.sekil(elips(s * (rx * 1.02 + 0.06 * i), my - 0.7 - 0.62 * i, 0.4 - 0.03 * i, 0.42), srenk, ka, -8 - i, "Örgü")
        if not hay:
            for s in (-1, 1):
                c.sekil(elips(s * rx * 1.02, my - 0.1, 0.36, 0.46), ten, ka, -3, "Kulak")
        c.sekil(kn, ten, ka, 0, "Yüz")
        # yüz öğeleri bakış yönüne kayar
        self.yuz = y = c.bos("Yüz ifadesi", ka, 0, my, 3)
        if hay:
            self._hayvan_yuz(hay, y, ka, my, rx, ry)
        else:
            for s in (-1, 1):
                c.hale(s * rx * 0.58, -0.62, 0.55, "#ff8a7a", 0.42 if c.tarz != "koyu" else 0.2, y, 0.2, "Yanak")
            bn = {"kucuk": 0.8, "buyuk": 1.35}.get(p.get("burun"), 1.0)
            c.sekil(elips(0, -0.2, 0.27 * bn, 0.22 * bn), ton(ten, 0.9), y, 6, "Burun", w=ince)
        self._goz(y, hay)
        self._agiz(y, hay)
        if p.get("yas") == "yasli" and not hay:
            for s in (-1, 1):
                c.cizgi([(s * 1.28, 0.32), (s * 1.5, 0.42)], c.pal(ton(ten, 0.72)), ince * 0.7, y, 2, "Kırışık")
                c.cizgi([(s * 1.28, 0.2), (s * 1.5, 0.16)], c.pal(ton(ten, 0.72)), ince * 0.7, y, 2, "Kırışık")
                if p.get("sakal"):
                    continue
                c.cizgi(yumusak([(s * 0.42, -0.28), (s * 0.74, -0.55), (s * 0.82, -0.85)], False), c.pal(ton(ten, 0.78)), ince * 0.7, y, 2, "Gülme çizgisi")
        if p.get("sakal"):
            r = srenk
            ic = [(x * 0.62, -0.98 + z * 0.4) for x, z in elips(0, 0, 1, 1, 24)]
            c.sekil(yumusak([(-rx * 0.98, -0.1), (-rx * 0.6, -0.5), (-0.4, -0.5), (0, -0.42), (0.4, -0.5), (rx * 0.6, -0.5), (rx * 0.98, -0.1), (rx * 0.86, -1.35), (0.7, -2.35), (0, -2.6), (-0.7, -2.35), (-rx * 0.86, -1.35)]), r, y, 1.4, "Sakal", delik=[ic])
        if p.get("biyik"):
            b = yumusak([(0, -0.36), (0.45, -0.3), (0.95, -0.5), (1.22, -0.42), (0.95, -0.82), (0.4, -0.78), (0, -0.6), (-0.4, -0.78), (-0.95, -0.82), (-1.22, -0.42), (-0.95, -0.5), (-0.45, -0.3)])
            c.sekil(b, srenk, y, 5.4, "Bıyık", w=ince)
        if p.get("gozluk"):
            for s in (-1, 1):
                c.cizgi(elips(s * 0.76, 0.28, 0.66, 0.68, 36), "#4a3426" if c.tarz != "koyu" else "#8a93b8", 0.075, y, 9, "Gözlük", True)
                c.cizgi([(s * 1.4, 0.34), (s * rx, 0.5)], "#4a3426", 0.06, y, 9, "Gözlük sapı")
            c.cizgi([(-0.14, 0.36), (0.14, 0.36)], "#4a3426", 0.07, y, 9, "Gözlük köprüsü")
        # saç ve şapka
        if not hay and sap != "basortusu" and sac != "kel":
            ust = [(rx * 1.05 * math.cos(math.radians(a)), my + ry * 1.09 * math.sin(math.radians(a))) for a in range(12, 169, 6)]
            if sac == "kivircik":
                for i in range(9):
                    a = math.radians(8 + 164 * i / 8)
                    c.sekil(elips(rx * 0.95 * math.cos(a), my + 0.25 + ry * 0.95 * math.sin(a), 0.66, 0.62, 20), srenk, ka, 12, "Bukle", kz=9)
                c.sekil(yumusak([(-rx * 0.9, my + 0.7), (0, my + ry * 0.62), (rx * 0.9, my + 0.7), (rx * 0.7, my + ry * 0.95), (0, my + ry * 1.1), (-rx * 0.7, my + ry * 0.95)]), srenk, ka, 12.2, "Saç", kontur=False)
            else:
                on = [(-rx * 0.99, my + 0.35), (-rx * 0.8, my + 0.85), (-rx * 0.55, my + ry * 0.62), (-rx * 0.2, my + ry * 0.5), (rx * 0.1, my + ry * 0.66), (rx * 0.5, my + ry * 0.52), (rx * 0.8, my + 0.8), (rx * 0.99, my + 0.35)]
                if sac in ("uzun", "topuz", "orgu"):
                    on = [(-rx * 1.0, my + 0.1), (-rx * 0.85, my + 0.7), (-rx * 0.3, my + ry * 0.72), (rx * 0.05, my + ry * 0.82), (rx * 0.4, my + ry * 0.7), (rx * 0.88, my + 0.7), (rx * 1.0, my + 0.1)]
                c.sekil(ust + yumusak(on, False, 5), srenk, ka, 12, "Saç")
        self._sapka(sap, ka, my, rx, ry, ince)

    def _sapka(self, sap, ka, my, rx, ry, ince):
        c, r = self.c, self.p.get("sapka_renk")
        if sap == "basortusu":
            r = r or "#f6f1ea"
            dis = yumusak([(-rx * 0.6, my + ry * 1.12), (0, my + ry * 1.2), (rx * 0.6, my + ry * 1.12), (rx * 1.12, my + ry * 0.4), (rx * 1.15, my - ry * 0.4), (rx * 0.9, my - ry * 1.02), (0, my - ry * 1.2), (-rx * 0.9, my - ry * 1.02),
                           (-rx * 1.15, my - ry * 0.4), (-rx * 1.12, my + ry * 0.4)])
            c.sekil(dis, r, ka, 12, "Başörtüsü", delik=[elips(0, my - 0.12, rx * 0.9, ry * 0.86, 48)])
            c.sekil(yumusak([(-0.35, my - ry * 1.0), (0.35, my - ry * 1.0), (0.95, my - ry * 1.62), (0.2, my - ry * 1.5), (0, my - ry * 1.35), (-0.2, my - ry * 1.5), (-0.95, my - ry * 1.62)]), ton(r, 0.94), ka, 13, "Düğüm", w=ince)
        elif sap in ("kasket", "postaci"):
            r = r or ("#1f8a86" if sap == "postaci" else "#5b5048")
            c.sekil(yumusak([(-rx * 1.0, my + ry * 0.55), (-rx * 1.12, my + ry * 1.0), (-rx * 0.6, my + ry * 1.42), (0, my + ry * 1.5), (rx * 0.6, my + ry * 1.42), (rx * 1.12, my + ry * 1.0), (rx * 1.0, my + ry * 0.55), (0, my + ry * 0.66)]), r, ka, 16, "Şapka")
            c.sekil(yumusak([(-rx * 0.98, my + ry * 0.6), (0, my + ry * 0.74), (rx * 0.98, my + ry * 0.6), (rx * 0.8, my + ry * 0.36), (0, my + ry * 0.44), (-rx * 0.8, my + ry * 0.36)]), ton(r, 0.68), ka, 17, "Siperlik")
            if sap == "postaci":
                c.sekil(dik(0, my + ry * 0.84, 0.95, 0.62, 0.08), "#fff6dc", ka, 18, "Zarf arması", w=ince)
                c.cizgi([(-0.42, my + ry * 0.84 + 0.55), (0, my + ry * 0.84 + 0.25), (0.42, my + ry * 0.84 + 0.55)], None, ince * 0.8, ka, 18.5, "Zarf arması")
        elif sap == "asci":
            r = r or "#fdfbf5"
            c.sekil(yumusak([(-rx * 0.72, my + ry * 1.0), (-rx * 1.15, my + ry * 1.5), (-rx * 0.8, my + ry * 2.05), (-rx * 0.3, my + ry * 1.98), (rx * 0.1, my + ry * 2.18), (rx * 0.5, my + ry * 1.98), (rx * 0.95, my + ry * 1.98), (rx * 1.15, my + ry * 1.45),
                             (rx * 0.72, my + ry * 1.0)]), r, ka, 16, "Aşçı şapkası")
            c.sekil(dik(0, my + ry * 0.62, rx * 1.62, ry * 0.46, 0.15), ton(r, 0.96), ka, 17, "Şapka bandı")
            for x in (-0.6, 0.1, 0.75):
                c.cizgi([(x, my + ry * 1.2), (x * 1.15, my + ry * 1.55)], c.pal(ton(r, 0.8)), ince * 0.7, ka, 17.5, "Kıvrım", sivri=True)
        elif sap == "hasir":
            r = r or "#e6c06a"
            c.sekil(elips(0, my + ry * 0.68, rx * 1.55, 0.52), r, ka, 16, "Hasır şapka")
            c.sekil(yumusak([(-rx * 0.8, my + ry * 0.72), (-rx * 0.72, my + ry * 1.3), (0, my + ry * 1.5), (rx * 0.72, my + ry * 1.3), (rx * 0.8, my + ry * 0.72), (0, my + ry * 0.64)]), r, ka, 17, "Hasır tepe")
            c.sekil(yumusak([(-rx * 0.8, my + ry * 0.74), (0, my + ry * 0.66), (rx * 0.8, my + ry * 0.74), (rx * 0.77, my + ry * 0.94), (0, my + ry * 0.88), (-rx * 0.77, my + ry * 0.94)]), "#c0432f", ka, 18, "Kurdele", w=ince)
        elif sap in ("takke", "bere"):
            r = r or ("#f7f3ea" if sap == "takke" else "#c0392b")
            c.sekil(yumusak([(-rx * 0.93, my + ry * 0.62), (-rx * 0.86, my + ry * 1.05), (0, my + ry * 1.36), (rx * 0.86, my + ry * 1.05), (rx * 0.93, my + ry * 0.62), (0, my + ry * 0.72)]), r, ka, 16, "Takke" if sap == "takke" else "Bere")
            if sap == "bere":
                c.sekil(dik(0, my + ry * 0.55, rx * 1.95, 0.56, 0.26), ton(r, 1.25), ka, 17, "Bere bandı")
                c.sekil(elips(0, my + ry * 1.45, 0.46), ton(r, 1.4), ka, 17, "Ponpon")
        elif sap == "kavuk":
            c.sekil(yumusak([(-rx * 0.95, my + ry * 0.5), (-rx * 1.15, my + ry * 1.0), (-rx * 0.6, my + ry * 1.4), (rx * 0.6, my + ry * 1.4), (rx * 1.15, my + ry * 1.0), (rx * 0.95, my + ry * 0.5), (0, my + ry * 0.66)]), "#fdfaf2", ka, 17, "Sarık")
            c.sekil(elips(0, my + ry * 1.38, rx * 0.5, ry * 0.42), r or "#b03a2e", ka, 16, "Kavuk")
            for s in (-1, 0.1, 1):
                c.cizgi(yumusak([(s * rx * 0.8 - 0.4, my + ry * 0.62), (s * rx * 0.5, my + ry * 0.98), (s * rx * 0.5 + 0.7, my + ry * 1.3)], False), c.pal("#cfc6b2"), ince * 0.7, ka, 18, "Sarık kıvrımı")
        elif sap == "tac":
            c.sekil([(-1.25, my + ry * 0.75), (-1.45, my + ry * 1.45), (-0.7, my + ry * 1.12), (0, my + ry * 1.6), (0.7, my + ry * 1.12), (1.45, my + ry * 1.45), (1.25, my + ry * 0.75)], r or "#ffcf3f", ka, 17, "Taç")
            c.sekil(elips(0, my + ry * 0.98, 0.2), "#e0364a", ka, 18, "Taş", w=ince)

    def _kulak(self, hay, ka, my, rx, ry):
        c, (ana, acik, tur, _, _) = self.c, hay
        if self.p["tur"] == "aslan":
            for i in range(16):
                a = 2 * math.pi * i / 16
                c.sekil(elips(rx * 1.12 * math.cos(a), my + ry * 1.12 * math.sin(a), 0.72, 0.72, 18), "#a85a24", ka, -7, "Yele", kz=-9)
        if self.p["tur"] == "koyun":
            for i in range(13):
                a = 2 * math.pi * i / 13
                c.sekil(elips(rx * 0.98 * math.cos(a), my + ry * 0.98 * math.sin(a), 0.7, 0.7, 18), ana, ka, -5, "Yün", kz=-7)
        for s in (-1, 1):
            k = c.bos("Kulak", ka, s * rx * 0.68, my + ry * 0.68, -6)
            if tur == "sivri":
                n, m = [(-0.62, -0.25), (0.05 * s, 1.35), (0.66, -0.3)], [(-0.3, -0.05), (0.05 * s, 0.9), (0.36, -0.05)]
            elif tur == "yuvarlak":
                n, m = elips(0.12 * s, 0.3, 0.68), elips(0.12 * s, 0.3, 0.38)
            elif tur == "uzun":
                n, m = yumusak([(-0.4, -0.4), (-0.5, 1.2), (0.1 * s, 2.5), (0.5, 1.2), (0.4, -0.4)]), yumusak([(-0.18, 0), (-0.24, 1.2), (0.1 * s, 2.0), (0.24, 1.2), (0.18, 0)])
            elif tur == "sarkik":
                n, m = yumusak([(-0.1 * s, 0.35), (0.7 * s, 0.4), (1.15 * s, -0.8), (0.9 * s, -1.9), (0.35 * s, -1.6), (0.1 * s, -0.4)]), None
            else:
                n, m = yumusak([(0.1 * s, 0.1), (0.8 * s, 0.35), (1.6 * s, -0.1), (1.0 * s, -0.55), (0.2 * s, -0.5)]), yumusak([(0.4 * s, 0.0), (0.8 * s, 0.12), (1.3 * s, -0.1), (0.9 * s, -0.3), (0.4 * s, -0.3)])
            c.sekil(n, ton(ana, 0.75) if tur == "sarkik" else ana, k, 13 if tur == "sarkik" else 0, "Kulak")
            if m:
                c.sekil(m, "#f3b6ae" if self.p["tur"] not in ("porsuk", "ayi") else ton(ana, 0.7), k, 1, "Kulak içi", kontur=False)
            if self.p["tur"] == "inek":
                c.sekil(yumusak([(-0.7 * s, 0.5), (-0.5 * s, 1.3), (-0.05 * s, 1.75), (-0.1 * s, 0.6)]), "#e9d9ae", k, -1, "Boynuz")

    def _hayvan_yuz(self, hay, y, ka, my, rx, ry):
        c, (ana, acik, _, burun, _), t = self.c, hay, self.p["tur"]
        ince = c.w * 0.65
        if t == "porsuk":
            for s in (-1, 1):
                c.sekil(yumusak([(s * 0.3, 1.7), (s * 1.05, 1.5), (s * 1.3, 0.2), (s * 1.15, -0.9), (s * 0.55, -0.6), (s * 0.35, 0.4)]), "#2a2626", y, 0.6, "Yüz şeridi", kontur=False)
            c.sekil(yumusak([(-0.3, 1.8), (0.3, 1.8), (0.34, 0.2), (1.0, -0.9), (0, -1.7), (-1.0, -0.9), (-0.34, 0.2)]), acik, y, 0.8, "Yüz akı", kontur=False)
        elif t == "koyun":
            c.sekil(yumusak([(-1.3, 0.9), (0, 1.2), (1.3, 0.9), (1.25, -0.7), (0, -1.75), (-1.25, -0.7)]), acik, y, 0.4, "Yüz", w=ince)
            for x in (-0.6, 0, 0.6):
                c.sekil(elips(x, 1.35, 0.5, 0.46, 18), ana, y, 1.2, "Kâkül", kz=0.9)
        elif t == "inek":
            c.sekil(yumusak([(0.2, 1.75), (1.5, 1.2), (1.6, 0), (0.7, -0.3), (0.3, 0.7)]), "#5a3a2a", y, 0.4, "Leke", kontur=False)
        elif t in ("tilki", "kurt"):
            for s in (-1, 1):
                c.sekil(yumusak([(s * 0.15, -0.2), (s * 1.2, -0.15), (s * 1.85, -0.45), (s * 1.3, -1.3), (s * 0.2, -1.75)]), acik, y, 0.5, "Yanak akı", kontur=False)
        elif t == "kedi":
            for x in (-0.45, 0, 0.45):
                c.cizgi([(x, 1.75), (x * 0.8, 1.15)], c.pal(ton(ana, 0.62)), 0.12, y, 0.5, "Çizgi", sivri=True)
        c.sekil(elips(0, -0.72, 0.98 if t not in ("inek", "domuz", "esek") else 1.2, 0.66 if t not in ("inek", "esek") else 0.8), acik, y, 1.6, "Ağız çevresi", kontur=t in ("inek", "domuz", "esek"), w=ince)
        if t == "domuz":
            c.sekil(elips(0, -0.42, 0.62, 0.44), burun, y, 6, "Burun", w=ince)
            for s in (-1, 1):
                c.sekil(elips(s * 0.22, -0.42, 0.1, 0.16), "#a85858", y, 6.5, "Burun deliği", kontur=False)
        elif t in ("inek", "esek"):
            for s in (-1, 1):
                c.sekil(elips(s * 0.45, -0.5, 0.12, 0.17), burun, y, 6, "Burun deliği", kontur=False)
        else:
            c.sekil(yumusak([(-0.36, -0.2), (0, -0.12), (0.36, -0.2), (0.2, -0.5), (0, -0.6), (-0.2, -0.5)]), burun, y, 6, "Burun", w=ince)
            c.hale(-0.1, -0.24, 0.13, "#ffffff", 0.8, y, 6.5, "Burun parıltısı")
        if t in ("kedi", "fare", "tavsan"):
            for s in (-1, 1):
                for a in (-0.12, 0.12):
                    c.cizgi([(s * 0.75, -0.62 + a), (s * 1.9, -0.6 + a * 3.2)], None, 0.035, y, 6, "Bıyık teli", sivri=True)

    def _goz(self, y, hay=None, gx=0.76, gy=0.28, r=0.54, z=4):
        c = self.c
        self.gozler, self.bebek = [], []
        for s in (-1, 1):
            g = c.bos("Göz", y, s * gx, gy, z)
            c.sekil(elips(0, 0, r, r * 1.08, 36), "#ffffff", g, 0, "Göz akı", tur="duz", w=c.w * 0.8)
            b = c.bos("Göz bebeği", g, 0, 0, 0.8)
            ir = self.p.get("goz_renk") or "#3a2417"
            c.sekil(elips(0, 0, r * 0.62, r * 0.68, 28), ir, b, 0, "İris", kontur=False)
            c.sekil(elips(0, 0, r * 0.4, r * 0.44, 24), "#0d0907", b, 0.2, "Göz bebeği", kontur=False, tur="duz")
            c.sekil(elips(-r * 0.2, r * 0.24, r * 0.19, n=16), "#ffffff", b, 0.4, "Göz ışığı", kontur=False, tur="duz")
            self.gozler.append(g)
            self.bebek.append(b)
            # üst göz kapağı: her duygunun kesim çizgisi ayrı
            ten = "#2a2626" if hay and self.p["tur"] == "porsuk" else hay[1] if hay and self.p["tur"] == "koyun" else self.ten
            for d in sorted(self.duygular & set(KAPAK)):
                o, e = KAPAK[d]
                cz = lambda x: (o + e * x * s) * r  # noqa: E731,B023
                n = [(px, py) for px, py in elips(0, 0, r * 1.02, r * 1.1, 72, -90, 270) if py > cz(px / r)]
                kap = c.bos("Göz kapağı " + d, g, 0, 0, 1.6)
                c.sekil(n, ton(ten, 0.93), kap, 0, "Göz kapağı", kontur=False, tur="duz")
                c.cizgi([n[0], n[-1]], None, c.w * 0.75, kap, 0.3, "Kapak çizgisi")
                self.kapak.append((kap, d))
            k = c.bos("Kaş", y, s * gx, gy + r + 0.32, z + 3)
            kr = self.p.get("sac_renk") or ("#d8d4ce" if self.p.get("yas") == "yasli" else "#3a2417")
            if hay or self.kus:
                kr = "#2a1d18"
            kn = yumusak([(-0.46 * s, -0.02), (0, 0.1), (0.46 * s, -0.04)], False)
            if self.p.get("yas") == "yasli" and not hay:
                c.cizgi(kn, None, 0.13 + c.w * 0.6, k, -0.2, "Kaş kontur")
            c.cizgi(kn, c.pal(kr), 0.13, k, 0, "Kaş")
            self.kaslar.append((k, s))

    def _agiz(self, y, hay):
        c, p = self.c, self.p
        my = -0.98 if hay else -1.05
        if p.get("biyik"):
            my = -1.12 if not p.get("sakal") else -1.0
        elif p.get("sakal"):
            my = -0.92
        self.agiz = a = c.bos("Ağız", y, 0, my, 5)
        ic, dil, w = "#6b1a1e", "#e8747a", c.w * 0.85
        for d in self.duygular:
            b = c.bos("Ağız " + d, a, 0, 0)
            if d == "mutlu":
                c.sekil(yumusak([(-0.68, 0.16), (0, 0.1), (0.68, 0.16), (0.42, -0.38), (0, -0.52), (-0.42, -0.38)]), ic, b, 0, "Gülen ağız")
                c.sekil([(-0.5, 0.1), (0.5, 0.1), (0.44, -0.05), (-0.44, -0.05)], "#ffffff", b, 0.4, "Diş", kontur=False, tur="duz")
                c.sekil(elips(0, -0.33, 0.27, 0.13, 18), dil, b, 0.4, "Dil", kontur=False)
            elif d == "uzgun":
                c.cizgi(yumusak([(-0.46, -0.22), (0, 0.04), (0.46, -0.22)], False), None, w, b, 0, "Üzgün ağız")
            elif d == "kizgin":
                c.sekil(yumusak([(-0.55, -0.1), (0, 0.14), (0.55, -0.1), (0.5, -0.32), (0, -0.2), (-0.5, -0.32)]), "#ffffff", b, 0, "Sıkılan diş", tur="duz")
                for x in (-0.25, 0, 0.25):
                    c.cizgi([(x, 0.06), (x, -0.24)], None, w * 0.5, b, 0.4, "Diş arası")
            elif d == "saskin":
                c.sekil(elips(0, -0.12, 0.28, 0.38, 28), ic, b, 0, "Şaşkın ağız")
            elif d == "korkmus":
                c.cizgi([(-0.5, -0.1), (-0.3, 0.06), (-0.1, -0.12), (0.1, 0.06), (0.3, -0.12), (0.5, 0.04)], None, w, b, 0, "Titrek ağız")
            elif d == "dusunceli":
                c.cizgi(yumusak([(-0.28, -0.06), (0.05, -0.02), (0.36, 0.1)], False), None, w, b, 0, "Kararsız ağız")
            elif d == "uykulu":
                c.sekil(elips(0, -0.08, 0.14, 0.12, 16), ic, b, 0, "Uyuyan ağız")
            else:
                c.cizgi(yumusak([(-0.4, 0.04), (0, -0.08), (0.4, 0.04)], False), None, w, b, 0, "Ağız")
            self.agizlar[d] = b
        b = self.agizlar["konus"] = c.bos("Ağız konuşma", a, 0, 0.08)
        c.sekil(yumusak([(-0.42, 0.0), (0, 0.06), (0.42, 0.0), (0.34, -0.48), (0, -0.66), (-0.34, -0.48)]), ic, b, 0, "Konuşan ağız")
        c.sekil([(-0.32, -0.0), (0.32, -0.0), (0.28, -0.14), (-0.28, -0.14)], "#ffffff", b, 0.4, "Diş", kontur=False, tur="duz")
        c.sekil(elips(0, -0.44, 0.22, 0.13, 18), dil, b, 0.4, "Dil", kontur=False)

    # ------------------------------------------------------------------ kuş
    def _kus(self):
        c, p, k = self.c, self.p, self.kok
        ana, acik, gaga = KUS[p["tur"]]
        ana, acik = p.get("ust_renk") or ana, p.get("alt_renk") or acik
        self.ten, self.B, self.G = ana, 1.0, 5.0
        ince, t = c.w * 0.65, p["tur"]
        self.bacak = {}
        for s, a in ((-1, "L"), (1, "R")):
            h = c.bos("Bacak " + a, k, s * 0.6, 1.1, 8)
            for q in ([(0, 0.2), (0, -0.95)], [(-0.4, -1.08), (0, -0.92), (0.4, -1.08)], [(0, -0.92), (0, -1.12)]):
                c.cizgi(q, None, 0.11 + c.w, h, 0, "Ayak kontur")
                c.cizgi(q, c.pal(gaga if t != "karga" else "#55555e"), 0.11, h, 0.5, "Ayak")
            self.bacak[a] = (h, None, None, 1.0)
        self.gov = go = c.bos("Gövde", k, 0, 1.0)
        self.kuyruk = q = c.bos("Kuyruk", go, 0, 0.4, 4)
        c.sekil(yumusak([(-0.5, 0.4), (-0.7, -1.0), (0, -1.5), (0.7, -1.0), (0.5, 0.4)]), ton(ana, 0.75), q, 0, "Kuyruk")
        c.sekil(yumusak([(-0.9, 0.15), (-1.9, 1.3), (-1.85, 3.0), (-1.75, 4.6), (-0.95, 5.9), (0, 6.2), (0.95, 5.9), (1.75, 4.6), (1.85, 3.0), (1.9, 1.3), (0.9, 0.15), (0, -0.05)]), ana, go, 20, "Gövde")
        c.sekil(yumusak([(-1.15, 0.6), (-1.3, 1.8), (-0.8, 3.0), (0, 3.25), (0.8, 3.0), (1.3, 1.8), (1.15, 0.6), (0, 0.15)]), acik if t != "muhabbet" else ton(ana, 1.25), go, 21, "Karın", kontur=False)
        for i, (x, y) in enumerate(((-0.6, 2.3), (0, 2.5), (0.6, 2.3), (-0.35, 1.6), (0.35, 1.6), (0, 0.95))):
            c.cizgi(yumusak([(x - 0.2, y + 0.08), (x, y - 0.1), (x + 0.2, y + 0.08)], False), c.pal(ton(acik, 0.8)), 0.05, go, 21.5, "Tüy", sivri=True)
        self.kol = {}
        for s, a in ((-1, "L"), (1, "R")):
            o = c.bos("Kanat " + a, go, s * 1.62, 3.5, 30)
            n = [(0.25 * -s, 0.35), (0.42 * s, 0.1), (0.55 * s, -1.2), (0.3 * s, -2.35), (0.02, -2.6), (-0.1 * s, -2.2), (-0.35 * s, -2.1), (-0.4 * s, -1.6), (-0.6 * s, -1.0), (-0.55 * s, -0.1)]
            c.sekil(yumusak(n), ton(ana, 0.86), o, 1, "Kanat")
            for y in (-0.6, -1.15, -1.7):
                c.cizgi(yumusak([(-0.35 * s, y), (0, y - 0.22), (0.32 * s, y - 0.05)], False), None, ince * 0.7, o, 1.5, "Kanat tüyü", sivri=True)
            e = c.bos("El " + a, o, 0, -2.3, 3)
            self.kol[a] = (o, None, e, s)
        self.kolboy = (1.3, 1.2)
        self.kafa = ka = c.bos("Kafa", go, 0, 3.6, 40)
        self.my, self.rx, self.ry = 1.05, 1.75, 1.75
        if t in ("muhabbet", "papagan"):
            c.sekil(yumusak([(-1.55, 1.2), (-0.9, 2.2), (0, 2.5), (0.9, 2.2), (1.55, 1.2), (1.2, -0.1), (0, -0.55), (-1.2, -0.1)]), acik, ka, -10, "Yüz maskesi", kontur=False)
            for y in (1.9, 2.15):
                for s in (-1, 1):
                    c.cizgi(yumusak([(s * 0.35, y), (s * 0.8, y - 0.1), (s * 1.2, y - 0.4)], False), c.pal(ton(ana, 0.45)), 0.06, ka, -9, "Alın çizgisi", sivri=True)
        if t in ("tavuk",):
            for x, r in ((-0.35, 0.36), (0.1, 0.46), (0.5, 0.32)):
                c.sekil(elips(x, 2.55, r, r * 1.2, 20), "#e0342c", ka, -25, "İbik")
        if t in ("karga", "serce", "civciv", "guvercin"):
            for a in (-0.4, 0, 0.4):
                c.cizgi([(a * 0.6, 2.4), (a * 1.6, 3.05)], None, 0.12, ka, -25, "Tepe tüyü", sivri=True)
        self.yuz = y = c.bos("Yüz ifadesi", ka, 0, 1.05, 3)
        if t == "baykus":
            for s in (-1, 1):
                c.sekil(elips(s * 0.72, 0.2, 0.82, 0.86), acik, y, 1, "Göz çevresi", w=ince)
        self._goz(y, None, 0.78, 0.2, 0.5)
        # gaga: alt parça konuşurken iner
        self.agiz = a = c.bos("Gaga", y, 0, -0.5, 6)
        self.gaga = b = c.bos("Alt gaga", a, 0, -0.1)
        g = 1.25 if t == "karga" else 1.0
        c.sekil(yumusak([(-0.34 * g, 0.1), (0.34 * g, 0.1), (0.2 * g, -0.28 * g), (0, -0.42 * g), (-0.2 * g, -0.28 * g)]), ton(gaga, 0.75), b, 0, "Alt gaga")
        c.sekil(yumusak([(-0.46 * g, 0.12), (0, 0.42), (0.46 * g, 0.12), (0.25 * g, -0.18), (0, -0.46 * g), (-0.25 * g, -0.18)]), gaga, a, 1, "Üst gaga")
        if t == "tavuk":
            c.sekil(elips(0, -0.72, 0.24, 0.4, 20), "#e0342c", b, -0.8, "Sakal")

    # ------------------------------------------------------------------ hareket
    def oynat(self, kayit, kare0, fps, sure, adim=1):
        c, k, o = self.c, self.kok, self.oyun
        n = round(sure * fps)
        for i in range(0, n + 1, adim):
            t = i / fps
            f = kare0 + i
            d = o.durum(t)
            y = lambda ob, yol, j, v: kayit.yaz(ob, yol, j, f, v)  # noqa: E731
            y(k, "location", 0, self.yer[0] + (d["x"] - o.x0) * c.en / 2 + d.get("x_ek", 0))
            g = self.olcek * 3.0 / (1 + 0.35 * d["y"])
            y(self.golge, "location", 0, self.yer[0] + (d["x"] - o.x0) * c.en / 2)
            y(self.golge, "scale", 0, g)
            y(self.golge, "scale", 2, g * 0.16)
            y(k, "location", 2, self.yer[1] + d["y"] * self.olcek)
            y(k, "rotation_euler", 1, math.radians(d["don"]))
            y(self.gov, "rotation_euler", 1, math.radians(d["egim"]))
            y(self.gov, "scale", 2, d["ez"])
            y(self.gov, "scale", 0, 1 + (1 - d["ez"]) * 0.6)
            y(self.kafa, "rotation_euler", 1, math.radians(d["kafa"]))
            y(self.kafa, "location", 2, (3.6 if self.kus else self.G - 0.15) + d["kafay"])
            bak = max(-1, min(1, d["bak"]))
            y(self.yuz, "location", 0, bak * self.rx * 0.24)
            y(self.yuz, "scale", 0, 1 - 0.08 * abs(bak))
            if getattr(self, "kuyruk", None):
                y(self.kuyruk, "rotation_euler", 1, math.radians(9 * math.sin(t * 3.2 + o.faz)))
            # kollar
            top = sum(self.kolboy)
            for a in "LR":
                om, di, el, s = self.kol[a]
                hx, hy = d["el" + a]
                if self.kus:
                    ac = math.atan2(-hx * s, -hy)
                    if d["kanat"]:
                        ac += (-s * math.radians(70 + 55 * math.sin(t * 22)) - ac) * d["kanat"]
                    y(om, "rotation_euler", 1, ac * 0.92 if hy > -0.7 or d["kanat"] else ac * 0.4)
                    y(el, "rotation_euler", 1, -ac * 0.92 if hy > -0.7 else -ac * 0.4)
                    continue
                # dirsek kol aşağıdayken ve el göğse gelince dışa/aşağı, el kalkınca aşağı bakar; geçiş yumuşaktır
                q = max(1 - yum((hy + 0.55) / 0.3), 1 - yum((hx + 0.15) / 0.2))
                (A1, B1), (A2, B2) = (kol_coz(hx * top * s, hy * top, *self.kolboy, ters=k * s) for k in (1, -1))
                A2 += round((A1 - A2) / (2 * math.pi)) * 2 * math.pi
                A, B = A2 + (A1 - A2) * q, B2 + (B1 - B2) * q
                y(om, "rotation_euler", 1, A)
                y(di, "rotation_euler", 1, B)
                y(el, "rotation_euler", 1, 0.0 if hy < -0.6 else -(A + B) * 0.75)
            # bacaklar
            for a in "LR":
                h, di, ay, u = self.bacak[a]
                ax, az = d["ayak" + a]
                if di is None:
                    y(h, "rotation_euler", 1, math.radians(-28 * ax))
                    y(h, "location", 2, 1.1 + 0.35 * az)
                    continue
                L = 2 * u
                A, B = kol_coz(ax * L * 0.62, -L * 0.998 + az * L * 0.6, u, u, ters=1 if bak >= 0 else -1)
                y(h, "rotation_euler", 1, A)
                y(di, "rotation_euler", 1, B)
                y(ay, "rotation_euler", 1, -(A + B) * 0.8)
            # yüz
            dg, ag = d["duygu"], d["agiz"]
            for g in self.gozler:
                y(g, "scale", 2, d["goz"] * (1.14 if dg in ("saskin", "korkmus") else 1))
                y(g, "scale", 0, 1.1 if dg in ("saskin", "korkmus") else 1)
            for b in self.bebek:
                y(b, "location", 0, bak * 0.17)
                y(b, "location", 2, 0.16 * max(-1, min(1, d["baky"])))
                y(b, "scale", 0, 0.72 if dg in ("saskin", "korkmus") else 1)
                y(b, "scale", 2, 0.72 if dg in ("saskin", "korkmus") else 1)
            kas = {"mutlu": (0.12, 0), "uzgun": (0.08, 17), "kizgin": (-0.2, -21), "saskin": (0.34, 4), "korkmus": (0.22, 20), "dusunceli": (0.05, 0), "uykulu": (-0.04, 6)}.get(dg, (0, 0))
            for q, s in self.kaslar:
                y(q, "location", 2, (0.2 if self.kus else 0.28) + (0.5 if self.kus else 0.54) + 0.32 + kas[0] + (0.24 if dg == "dusunceli" and s > 0 else 0))
                y(q, "rotation_euler", 1, math.radians(kas[1] * s))
            for q, ad in self.kapak:
                for e in (0, 2):
                    y(q, "scale", e, 1.0 if ad == dg else 0.0)
            if self.kus:
                y(self.gaga, "location", 2, -0.1 - 0.26 * (ag or (0.5 if dg == "saskin" else 0)))
            else:
                aktif = "konus" if ag is not None and ag > 0.12 else dg
                for q, b in self.agizlar.items():
                    for e in (0, 2):
                        v = 0.0 if q != aktif else 1.0
                        if q == aktif == "konus":
                            v = 0.35 + 0.85 * ag if e else 1.12 - 0.25 * ag
                        y(b, "scale", e, v)
        ani = [b for k, b in self.agizlar.items() if k != "konus"] + [k for k, _ in self.kapak]
        return {(b, "scale", e) for b in ani for e in (0, 2)}
