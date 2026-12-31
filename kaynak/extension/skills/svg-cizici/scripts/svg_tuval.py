"""Şemaların ortak çizim yüzeyi: renkler, kutu biçimleri, yazı, bağlantı ve ok uçları.

Yalnızca mutlak koordinat ve temel öğeler kullanılır. Ok uçları <marker> yerine çizilmiş
üçgendir; Word, PowerPoint ve PDF'te aynı görünür.
"""
from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET

import svg_yazi as yz
from svg_temizle import SVG

# ad: (dolgu, çizgi, yazı)
RENK = {
    "beyaz": ("#ffffff", "#2b2b2b", "#111111"), "gri": ("#f1f2f4", "#6b7280", "#1f2937"), "mavi": ("#e3eefb", "#2a65ad", "#12335c"),
    "yesil": ("#e2f3e8", "#2c7a4b", "#143d26"), "sari": ("#fdf1cf", "#a87708", "#4d3603"), "kirmizi": ("#fbe4e2", "#b3372e", "#5c1a15"),
    "mor": ("#ede7f8", "#6b4fa8", "#33225a"), "turkuaz": ("#ddf2f2", "#1f7a80", "#0e3f43"), "turuncu": ("#fde8d7", "#b85c14", "#582a06"),
}
SIRA = ["mavi", "turuncu", "yesil", "mor", "turkuaz", "sari", "kirmizi", "gri"]
STIL = {
    "akademik": {"zemin": "#ffffff", "cizgi": "#2b2b2b", "yazi": "#111111", "grup": ("#fafafa", "#8a8a8a"), "varsayilan": "beyaz", "kose": 2, "kalem": 1.2,
                 "ek": {"vurgu": ("#e4e4e4", "#2b2b2b", "#111111"), "koyu": ("#3a3a3a", "#1f1f1f", "#ffffff"), "soluk": ("#ffffff", "#9a9a9a", "#555555")}},
    "renkli": {"zemin": "#ffffff", "cizgi": "#4b5563", "yazi": "#1f2937", "grup": ("#f8f9fb", "#b6bdc8"), "varsayilan": "mavi", "kose": 7, "kalem": 1.4,
               "ek": {"vurgu": ("#2a65ad", "#1d4a80", "#ffffff"), "koyu": ("#334155", "#1e293b", "#ffffff"), "soluk": ("#f8f9fb", "#b6bdc8", "#5b6472")},
               "sekil": {"karar": "sari", "hap": "yesil", "veri": "mor", "silindir": "turkuaz", "altigen": "turuncu"}},
    "koyu": {"zemin": "#151a21", "cizgi": "#a9b4c2", "yazi": "#e8edf3", "grup": ("#1c232c", "#465363"), "varsayilan": "mavi", "kose": 7, "kalem": 1.4,
             "renk": {"beyaz": ("#1f2731", "#a9b4c2", "#e8edf3"), "gri": ("#2a333e", "#8b98a8", "#e8edf3"), "mavi": ("#1b324d", "#6ea8e8", "#e3eefb"),
                      "yesil": ("#1b3a29", "#66bb87", "#e2f3e8"), "sari": ("#43350f", "#dcb14a", "#fdf1cf"), "kirmizi": ("#4a211e", "#e3847b", "#fbe4e2"),
                      "mor": ("#32284d", "#a98fe0", "#ede7f8"), "turkuaz": ("#15393b", "#5dbcc2", "#ddf2f2"), "turuncu": ("#472b14", "#e39a5b", "#fde8d7")},
             "ek": {"vurgu": ("#6ea8e8", "#a7cbf3", "#0c1a2a"), "koyu": ("#0d1116", "#a9b4c2", "#e8edf3"), "soluk": ("#1c232c", "#465363", "#9aa6b5")},
             "sekil": {"karar": "sari", "hap": "yesil", "veri": "mor", "silindir": "turkuaz", "altigen": "turuncu"}},
}
_ES = {"blue": "mavi", "green": "yesil", "yeşil": "yesil", "sarı": "sari", "yellow": "sari", "red": "kirmizi", "kırmızı": "kirmizi", "purple": "mor", "orange": "turuncu", "gray": "gri", "grey": "gri", "white": "beyaz", "highlight": "vurgu"}
KOD = 0.82          # kod yazısının gövde yazısına oranı
s = lambda v: f"{v:.2f}".rstrip("0").rstrip(".") if v % 1 else f"{v:.0f}"


class Tuval:
    def __init__(self, stil="akademik", yazi="sans", boy=14.0):
        if stil not in STIL:
            raise ValueError("stil şunlardan biri olmalı: " + ", ".join(STIL))
        self.st, self.stil, self.aile, self.boy = STIL[stil], stil, "serif" if yazi == "serif" else "sans", float(boy)
        self.alt, self.orta, self.ust = [], [], []      # gruplar, bağlantılar, düğümler
        self.k = [math.inf, math.inf, -math.inf, -math.inf]
        self.sayac = 0

    # ------------------------------------------------------------ ölçü ve renk
    def yay(self, x1, y1, x2, y2):
        self.k = [min(self.k[0], x1), min(self.k[1], y1), max(self.k[2], x2), max(self.k[3], y2)]

    def renk(self, ad="", sekil=""):
        ad = _ES.get((ad or "").lower(), (ad or "").lower())
        ad = ad or self.st.get("sekil", {}).get(sekil) or self.st["varsayilan"]
        return self.st["ek"].get(ad) or self.st.get("renk", RENK).get(ad) or self.st.get("renk", RENK)[self.st["varsayilan"]]

    def olc(self, metin, en, boy=None, kalin=False):
        boy = boy or self.boy
        l = yz.sar(metin, en, boy, self.aile, kalin) if metin else []
        return l, max((yz.genislik(x, boy, self.aile, kalin) for x in l), default=0), len(l) * boy * 1.3

    def olc_kod(self, kod, sekil="kutu"):
        l = yz.sar_kod(kod, 26 if sekil in ("karar", "elips") else 46)
        b = self.boy * KOD
        return l, max(yz.genislik(x, b, "mono") for x in l) + 16, len(l) * b * 1.35 + 8

    # ------------------------------------------------------------ öğeler
    @staticmethod
    def o(ad, ust=None, metin=None, **n):
        oz = {k.rstrip("_").replace("_", "-"): (s(v) if isinstance(v, (int, float)) else str(v)) for k, v in n.items() if v is not None}
        e = ET.Element(f"{{{SVG}}}{ad}", oz)
        e.text = metin
        if ust is not None:                             # öğe veya katman listesi
            ust.append(e)
        return e

    def yaz(self, ust, x, y, satirlar, boy=None, hiza="middle", kalin=False, renk=None, egik=False, kalin_ilk=False):
        """Satırları (x, y) merkezine dikeyde ortalar."""
        boy = boy or self.boy
        t = self.o("text", ust, font_size=boy, text_anchor=hiza, fill=renk or self.st["yazi"], font_weight="bold" if kalin else None, font_style="italic" if egik else None)
        ilk = y - (len(satirlar) - 1) * boy * 1.3 / 2 + boy * 0.35
        for i, m in enumerate(satirlar):
            self.o("tspan", t, m, x=x, y=ilk + i * boy * 1.3, font_weight="bold" if kalin_ilk and i < kalin_ilk else None)
            w = yz.genislik(m, boy, self.aile, kalin or bool(kalin_ilk and i < kalin_ilk))
            sol = x - (w / 2 if hiza == "middle" else w if hiza == "end" else 0)
            self.yay(sol, ilk + (i - 0.8) * boy * 1.3, sol + w, ilk + (i + 0.25) * boy * 1.3)
        return t

    def sekil(self, ust, tur, x, y, w, h, renk, kalem=None, kesik=None):
        """x, y merkezdir."""
        d, c, _ = renk
        n = dict(fill=d, stroke=c, stroke_width=kalem or self.st["kalem"], stroke_dasharray=kesik, data_rol="sekil")
        a, b, sag, alt = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        self.yay(a, b, sag, alt)
        if tur == "karar":
            return self.o("polygon", ust, points=_nk([(x, b), (sag, y), (x, alt), (a, y)]), **n)
        if tur == "elips":
            return self.o("ellipse", ust, cx=x, cy=y, rx=w / 2, ry=h / 2, **n)
        if tur == "altigen":
            q = min(h / 2, w / 4)
            return self.o("polygon", ust, points=_nk([(a + q, b), (sag - q, b), (sag, y), (sag - q, alt), (a + q, alt), (a, y)]), **n)
        if tur == "veri":
            q = 14
            return self.o("polygon", ust, points=_nk([(a + q, b), (sag, b), (sag - q, alt), (a, alt)]), **n)
        if tur == "silindir":
            q, z = 7, 0.5523
            ust_, al_ = b + q, alt - q
            yol = (f"M{s(a)} {s(ust_)} C{s(a)} {s(ust_ - q * z)} {s(x - w / 2 * z)} {s(b)} {s(x)} {s(b)} C{s(x + w / 2 * z)} {s(b)} {s(sag)} {s(ust_ - q * z)} {s(sag)} {s(ust_)} "
                   f"L{s(sag)} {s(al_)} C{s(sag)} {s(al_ + q * z)} {s(x + w / 2 * z)} {s(alt)} {s(x)} {s(alt)} C{s(x - w / 2 * z)} {s(alt)} {s(a)} {s(al_ + q * z)} {s(a)} {s(al_)} Z "
                   f"M{s(a)} {s(ust_)} C{s(a)} {s(ust_ + q * z)} {s(x - w / 2 * z)} {s(ust_ + q)} {s(x)} {s(ust_ + q)} C{s(x + w / 2 * z)} {s(ust_ + q)} {s(sag)} {s(ust_ + q * z)} {s(sag)} {s(ust_)}")
            return self.o("path", ust, d=yol, **n)
        r = min(h / 2, w / 2) if tur == "hap" else self.st["kose"] + 6 if tur == "yuvarlak" else self.st["kose"]
        e = self.o("rect", ust, x=a, y=b, width=w, height=h, rx=r or None, **n)
        if tur == "altyordam":
            self.o("path", ust, d=f"M{s(a + 7)} {s(b)} L{s(a + 7)} {s(alt)} M{s(sag - 7)} {s(b)} L{s(sag - 7)} {s(alt)}", **{**n, "fill": "none"})
        return e

    def dugum(self, ad, x, y, w, h, satirlar, sekil="kutu", sinif="", hiza="middle", boy=None, kalin=False, kalin_ilk=0, katman=None, dolgu_bosluk=12, kod=None):
        renk = self.renk(sinif, sekil)
        g = self.o("g", katman if katman is not None else self.ust, id="d-" + ad, data_evren="dugum", data_ad=ad, data_kutu=" ".join(map(s, (x - w / 2, y - h / 2, w, h))), data_sekil=sekil)
        self.sekil(g, sekil, x, y, w, h, renk)
        if kod:
            self._kod(g, x, y + (4 if sekil == "silindir" else 0), w, satirlar, kod, sekil, renk, boy or self.boy)
        elif satirlar:
            self.yaz(g, x if hiza == "middle" else x - w / 2 + dolgu_bosluk, y + (4 if sekil == "silindir" else 0), satirlar, boy, hiza, kalin, renk[2], kalin_ilk=kalin_ilk)
        return g

    def _kod(self, g, x, y, w, satirlar, kod, sekil, renk, boy):
        """Üstte açıklama, altta eş aralıklı yazıyla kod. Kutuda koyu şerit üstünde sola dayalı, eşkenar dörtgende ortalı."""
        kb, ah = self.boy * KOD, len(satirlar) * boy * 1.3
        kh = len(kod) * kb * 1.35 + 8
        ust = y - (ah + kh + (6 if satirlar else 0)) / 2
        if satirlar:
            self.yaz(g, x, ust + ah / 2, satirlar, boy, renk=renk[2])
        orta, kw = ust + ah + (6 if satirlar else 0) + kh / 2, max(yz.genislik(m, kb, "mono") for m in kod) + 16
        ortali = sekil in ("karar", "elips")
        if not ortali:
            kw = max(kw, w - {"altyordam": 34, "veri": 48, "altigen": 48, "hap": 34}.get(sekil, 18))
            self.o("rect", g, x=x - kw / 2, y=orta - kh / 2, width=kw, height=kh, rx=3, fill=renk[2], fill_opacity=0.07, data_rol="kod-zemin")
        t = self.o("text", g, font_size=kb, font_family=yz.AILE["mono"], text_anchor="middle" if ortali else "start", fill=renk[2], data_rol="kod")
        for i, m in enumerate(kod):
            self.o("tspan", t, m, x=x if ortali else x - kw / 2 + 8, y=orta + (i - (len(kod) - 1) / 2) * kb * 1.35 + kb * 0.35)

    def bag(self, nokta, kaynak="", hedef="", tur="duz", bas=False, son=True, etiket=None, egri=None, yol_turu="dik", kalem=None):
        """nokta: [(x, y)…]. etiket: (satırlar, x, y, w, h). egri: hazır yol metni (nokta uçları verir)."""
        self.sayac += 1
        c = self.st["cizgi"]
        g = self.o("g", self.orta, id=f"b-{self.sayac}", data_evren="baglanti", data_kaynak=kaynak, data_hedef=hedef, data_yol=yol_turu, data_uc=("cift" if bas and son else "son" if son else "yok"))
        p = [tuple(q) for q in nokta]
        for q in p:
            self.yay(*q, *q)
        kisa = list(p)
        if son and not egri:
            kisa[-1] = _geri(p[-2], p[-1], 7)
        if bas and not egri:
            kisa[0] = _geri(p[1], p[0], 7)
        kesik = {"kesik": "5 4", "nokta": "1.5 3.5"}.get(tur)
        self.o("path", g, d=egri or yumusak(kisa, 5 if yol_turu == "dik" else 0), fill="none", stroke=c, stroke_width=(kalem or self.st["kalem"]) * (2 if tur == "kalin" else 1), stroke_dasharray=kesik, stroke_linejoin="round", data_rol="yol")
        if son:
            self.uc(g, p[-2], p[-1])
        if bas:
            self.uc(g, p[1], p[0])
        if etiket:
            l, x, y, w, h = etiket
            e = self.o("g", g, data_rol="etiket")
            self.o("rect", e, x=x - w / 2, y=y - h / 2, width=w, height=h, fill=self.st["zemin"], data_rol="zemin")
            self.yaz(e, x, y, l, self.boy * 0.88)
        return g

    def uc(self, g, a, b, boy=9, en=3.6):
        t = math.atan2(b[1] - a[1], b[0] - a[0])
        n = [(b[0], b[1])] + [(b[0] - boy * math.cos(t) + i * en * math.sin(t), b[1] - boy * math.sin(t) - i * en * math.cos(t)) for i in (1, -1)]
        self.o("polygon", g, points=_nk(n), fill=self.st["cizgi"], data_rol="uc")

    def baslik(self, metin):
        if metin:
            l, w, h = self.olc(metin, max(260, self.k[2] - self.k[0]), self.boy * 1.2, True)
            g = self.o("g", self.ust, id="baslik", data_evren="yazi")
            self.yaz(g, (self.k[0] + self.k[2]) / 2, self.k[1] - 18 - h / 2, l, self.boy * 1.2, kalin=True)

    def bitir(self, kaynak: dict, aciklama="", pay=16):
        x1, y1, x2, y2 = self.k
        x, y, w, h = math.floor(x1 - pay), math.floor(y1 - pay), math.ceil(x2 - x1 + 2 * pay), math.ceil(y2 - y1 + 2 * pay)
        kok = self.o("svg", None, width=w, height=h, viewBox=f"{x} {y} {w} {h}", font_family=yz.AILE[self.aile], role="img")
        self.o("title", kok, aciklama or kaynak.get("baslik") or "Şema")
        self.o("metadata", kok, json.dumps(kaynak, ensure_ascii=False), id="evren-kaynak")
        self.o("rect", kok, id="zemin", x=x, y=y, width=w, height=h, fill=self.st["zemin"], data_evren="zemin")
        for l in (self.alt, self.orta, self.ust):
            kok.extend(l)
        return kok


def _nk(p):
    return " ".join(f"{s(x)},{s(y)}" for x, y in p)


def _geri(a, b, d):
    u = math.dist(a, b) or 1
    d = min(d, u * 0.8)
    return b[0] - (b[0] - a[0]) * d / u, b[1] - (b[1] - a[1]) * d / u


def sade(p):
    """Üst üste gelen ve doğru üzerindeki ara noktaları atar."""
    out = []
    for q in p:
        if out and math.dist(out[-1], q) < 0.6:
            continue
        if len(out) > 1:
            (ax, ay), (bx, by) = out[-2], out[-1]
            if abs((bx - ax) * (q[1] - ay) - (by - ay) * (q[0] - ax)) < 0.5 * max(1, math.dist(out[-2], q)) and (bx - ax) * (q[0] - bx) + (by - ay) * (q[1] - by) >= 0:
                out[-1] = q
                continue
        out.append(q)
    return out if len(out) > 1 else list(p[:2])


def yumusak(p, r):
    """Çoklu doğruyu köşeleri yuvarlatılmış yola çevirir."""
    d = f"M{s(p[0][0])} {s(p[0][1])}"
    for i in range(1, len(p) - 1):
        q = min(r, math.dist(p[i - 1], p[i]) / 2, math.dist(p[i], p[i + 1]) / 2)
        if q < 0.5:
            d += f" L{s(p[i][0])} {s(p[i][1])}"
            continue
        a, b = _geri(p[i - 1], p[i], q), _geri(p[i + 1], p[i], q)
        d += f" L{s(a[0])} {s(a[1])} Q{s(p[i][0])} {s(p[i][1])} {s(b[0])} {s(b[1])}"
    return d + f" L{s(p[-1][0])} {s(p[-1][1])}"
