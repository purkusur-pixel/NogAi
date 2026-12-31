# ==== EVREN ÇİZİM MOTORU ====  (buradan aşağısı ortak bölümdür, elle değiştirmeyin)
# Yukarıdaki PARAMETRELER ve modelle(m) bölümünden FCStd, STEP, SVG ve denetim raporu üretir.
# FreeCAD'de makro olarak veya "freecadcmd" ile çalışır; yalnızca FreeCAD ile gelen modülleri kullanır.
import ast as _ast
import datetime as _dt
import json as _json
import math as _mt
import os as _os
import traceback as _tb
from xml.sax.saxutils import escape as _esc

import FreeCAD as App
import Part

_V = App.Vector
KAGITLAR = [("A4", 297, 210), ("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]
OLCEKLER = [10, 5, 2, 1, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01]
# görünüş: (ad, sağ yön, yukarı yön, bakana doğru yön) - ISO birinci açı (Avrupa) yerleşimi
YONLER = {
    "on": ("ÖN GÖRÜNÜŞ", (1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "ust": ("ÜST GÖRÜNÜŞ", (1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "sol": ("SOL YAN GÖRÜNÜŞ", (0, -1, 0), (0, 0, 1), (-1, 0, 0)),
    "sag": ("SAĞ YAN GÖRÜNÜŞ", (0, 1, 0), (0, 0, 1), (1, 0, 0)),
    "alt": ("ALT GÖRÜNÜŞ", (1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "arka": ("ARKA GÖRÜNÜŞ", (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "izo": ("İZOMETRİK", (1, 1, 0), (-1, 1, 2), (1, -1, 1)),
}
YUVA = {"on": (0, 0), "ust": (1, 0), "sol": (0, 1), "izo": (1, 1)}
KESIT_YON = {"x": "sol", "y": "on", "z": "ust"}
KALEM = {"gorunen": (0.5, ""), "gizli": (0.25, "3 1.5"), "eksen": (0.18, "8 1.5 1 1.5"), "olcu": (0.18, ""),
         "tarama": (0.13, ""), "cerceve": (0.7, ""), "antet": (0.25, ""), "yazi": (0.18, ""), "kesit": (0.5, "8 1.5 1 1.5")}
RENKLER = [(0.42, 0.55, 0.70), (0.93, 0.74, 0.22), (0.55, 0.68, 0.45), (0.78, 0.45, 0.38), (0.60, 0.60, 0.62), (0.58, 0.47, 0.70)]
TOL = 0.05  # mm: ölçü noktası ile model kenarı arasında kabul edilen en büyük fark


class CizimHatasi(Exception):
    pass


def _yaz(*l):
    """Windows'ta çıktı kod sayfası Türkçe harfi desteklemezse çizim yarıda kalmasın."""
    s = " ".join(map(str, l))
    try:
        print(s)
    except UnicodeError:
        print(s.encode("ascii", "replace").decode())


def _tr(x, basamak=2):
    s = f"{x:.{basamak}f}"
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return ("0" if s in ("-0", "") else s).replace(".", ",")


def _ascii(s):
    s = str(s).translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))
    s = "".join(c if c.isascii() and (c.isalnum() or c == "_") else "_" for c in s)
    return s if s[:1].isalpha() else "N_" + s


class Model:
    """modelle(m) fonksiyonuna verilen yardımcı. Ölçüler sayı değil parametre ifadesi olarak yazılır."""

    def __init__(self, belge, parametreler, bilgi, eksikler):
        self.doc, self.bilgi = belge, bilgi
        self.par, self.degerler = {}, {}
        self.parcalar, self.gorunus_l, self.olculer, self.notlar = [], [], [], []
        self.eksikler, self.kontroller, self.uyarilar = list(eksikler), [], []
        self.sabitler, self.kullanilan = set(), set()
        sayfa = belge.addObject("Spreadsheet::Sheet", "Parametreler")
        for s, b in zip("ABCDE", ("Ad", "Değer", "Birim", "Kaynak", "Açıklama")):
            sayfa.set(s + "1", b)
        for i, (ad, t) in enumerate(parametreler.items(), 2):
            t = tuple(t) + ("", "", "")
            deger, birim, kaynak, acik = t[0], t[1] or "mm", t[2] or "varsayim", t[3]
            if not ad.isascii() or not ad.isidentifier():
                raise CizimHatasi(f"Parametre adı Türkçe harf veya boşluk içermemeli: {ad}")
            if kaynak not in ("verildi", "varsayim", "hesap"):
                raise CizimHatasi(f"{ad}: kaynak 'verildi', 'varsayim' veya 'hesap' olmalı.")
            formul = None
            if isinstance(deger, str):
                formul, deger = deger, self._hesapla(deger)
            self.degerler[ad] = float(deger)
            # hesaplanan ölçü, dayandığı değerlerden biri varsayımsa varsayım sayılır
            varsayim = kaynak == "varsayim" or bool(formul and any(self.par[n]["varsayim"] for n in self._adlar(formul)))
            self.par[ad] = {"deger": float(deger), "birim": birim, "kaynak": kaynak, "aciklama": acik,
                            "formul": formul or "", "varsayim": varsayim}
            for s, d in zip("ACDE", (ad, birim, kaynak, acik)):
                if d:
                    sayfa.set(f"{s}{i}", "'" + str(d))
            sayfa.set(f"B{i}", "=" + self._fc(formul, "") if formul else repr(float(deger)))
            sayfa.setAlias(f"B{i}", "p_" + ad)
        self.sayfa = sayfa
        belge.recompute()
        self.kullanilan.clear()

    # ------------------------------------------------------------ ifadeler
    _FN = {"sqrt": _mt.sqrt, "abs": abs, "sin": lambda a: _mt.sin(_mt.radians(a)), "cos": lambda a: _mt.cos(_mt.radians(a)),
           "tan": lambda a: _mt.tan(_mt.radians(a)), "asin": lambda a: _mt.degrees(_mt.asin(a)),
           "acos": lambda a: _mt.degrees(_mt.acos(a)), "atan": lambda a: _mt.degrees(_mt.atan(a))}

    @staticmethod
    def _agac(ifade):
        try:
            return _ast.parse(str(ifade), mode="eval").body
        except SyntaxError:
            raise CizimHatasi(f"İfade okunamadı: {ifade!r}") from None

    def _adlar(self, ifade):
        return {n.id for n in _ast.walk(self._agac(ifade)) if isinstance(n, _ast.Name)} & set(self.par)

    def _hesapla(self, ifade):
        def h(n):
            if isinstance(n, _ast.Constant) and isinstance(n.value, (int, float)):
                return float(n.value)
            if isinstance(n, _ast.Name):
                if n.id == "pi":
                    return _mt.pi
                if n.id in self.degerler:
                    self.kullanilan.add(n.id)
                    return self.degerler[n.id]
                raise CizimHatasi(f"Tanımsız parametre: {n.id} ({ifade})")
            if isinstance(n, _ast.UnaryOp) and isinstance(n.op, (_ast.USub, _ast.UAdd)):
                return -h(n.operand) if isinstance(n.op, _ast.USub) else h(n.operand)
            if isinstance(n, _ast.BinOp):
                a, b = h(n.left), h(n.right)
                if isinstance(n.op, (_ast.Add, _ast.Sub)) and any(isinstance(k, _ast.Constant) and k.value for k in (n.left, n.right)):
                    self.sabitler.add(str(ifade))
                for t, f in ((_ast.Add, lambda: a + b), (_ast.Sub, lambda: a - b), (_ast.Mult, lambda: a * b),
                             (_ast.Div, lambda: a / b), (_ast.Pow, lambda: a ** b)):
                    if isinstance(n.op, t):
                        return f()
            if isinstance(n, _ast.Call) and isinstance(n.func, _ast.Name) and n.func.id in self._FN and len(n.args) == 1:
                return self._FN[n.func.id](h(n.args[0]))
            raise CizimHatasi(f"İfadede yalnızca + - * / ** ve sin, cos, tan, asin, acos, atan, sqrt, abs kullanılabilir: {ifade}")
        return h(self._agac(ifade))

    def _fc(self, ifade, onek="Parametreler."):
        """Python ifadesini FreeCAD ifadesine çevirir."""
        def c(n):
            if isinstance(n, _ast.Constant):
                return repr(float(n.value))
            if isinstance(n, _ast.Name):
                return repr(_mt.pi) if n.id == "pi" else f"{onek}p_{n.id}"
            if isinstance(n, _ast.UnaryOp):
                return ("(-1 * " if isinstance(n.op, _ast.USub) else "(1 * ") + c(n.operand) + ")"
            if isinstance(n, _ast.BinOp):
                o = {_ast.Add: "+", _ast.Sub: "-", _ast.Mult: "*", _ast.Div: "/", _ast.Pow: "^"}[type(n.op)]
                return f"({c(n.left)} {o} {c(n.right)})"
            if n.func.id in ("asin", "acos", "atan"):       # FreeCAD açı birimiyle döndürür
                return f"({n.func.id}({c(n.args[0])}) / 1 deg)"
            return f"{n.func.id}({c(n.args[0])})"
        return c(self._agac(ifade))

    def v(self, ifade):
        """İfadenin sayısal değeri."""
        if isinstance(ifade, (int, float)):
            return float(ifade)
        return self._hesapla(ifade)

    def _bagla(self, nesne, ozellik, ifade, eksi=False):
        d = self.v(ifade)
        if isinstance(ifade, (int, float)) or not self._adlar(ifade):
            if d:
                self.sabitler.add(f"{nesne.Label}: {ifade}")
            hedef = f"{d!r}"
        else:
            hedef = self._fc(ifade)
        nesne.setExpression(ozellik, f"(-1 * {hedef})" if eksi else hedef)

    # ------------------------------------------------------------ katılar
    def _yeni(self, tur, ad):
        n = self.doc.addObject(tur, _ascii(ad))
        n.Label = str(ad)
        return n

    _DONME = {"z": App.Rotation(), "x": App.Rotation(_V(0, 1, 0), 90), "y": App.Rotation(_V(1, 0, 0), -90)}

    def _yerlestir(self, n, konum, eksen="z"):
        if eksen not in self._DONME:
            raise CizimHatasi("eksen 'x', 'y' veya 'z' olmalı.")
        n.Placement = App.Placement(_V(), self._DONME[eksen])
        for k, e in zip("xyz", konum):
            self._bagla(n, f"Placement.Base.{k}", e)
        return self._hazir(n)

    def _hazir(self, n):
        self.doc.recompute()
        s = getattr(n, "Shape", None)
        if "Invalid" in n.State or s is None or s.isNull():
            raise CizimHatasi(f"'{n.Label}' oluşturulamadı: {n.getStatusString()}")
        return n

    def _boyut(self, ad, *olculer):
        for o in olculer:
            if self.v(o) <= 0:
                raise CizimHatasi(f"'{ad}': ölçü sıfırdan büyük olmalı ({o} = {self.v(o):g})")

    def kutu(self, ad, x, y, z, konum=(0, 0, 0), merkez=""):
        """Dikdörtgen prizma. konum en küçük köşe; merkez='xy' gibi yazılan eksenlerde orta nokta."""
        self._boyut(ad, x, y, z)
        n = self._yeni("Part::Box", ad)
        for o, e in zip(("Length", "Width", "Height"), (x, y, z)):
            self._bagla(n, o, e)
        return self._yerlestir(n, [f"({k}) - ({e})/2" if a in merkez else k for a, k, e in zip("xyz", konum, (x, y, z))])

    def silindir(self, ad, cap, boy, konum=(0, 0, 0), eksen="z"):
        """konum taban dairesinin merkezi; boy eksenin artı yönüne uzar."""
        self._boyut(ad, cap, boy)
        n = self._yeni("Part::Cylinder", ad)
        self._bagla(n, "Radius", f"({cap})/2")
        self._bagla(n, "Height", boy)
        return self._yerlestir(n, konum, eksen)

    def koni(self, ad, cap1, cap2, boy, konum=(0, 0, 0), eksen="z"):
        self._boyut(ad, boy)
        n = self._yeni("Part::Cone", ad)
        self._bagla(n, "Radius1", f"({cap1})/2")
        self._bagla(n, "Radius2", f"({cap2})/2")
        self._bagla(n, "Height", boy)
        return self._yerlestir(n, konum, eksen)

    def kure(self, ad, cap, konum=(0, 0, 0)):
        self._boyut(ad, cap)
        n = self._yeni("Part::Sphere", ad)
        self._bagla(n, "Radius", f"({cap})/2")
        return self._yerlestir(n, konum)

    def cokgen(self, ad, kenar, boy, konum=(0, 0, 0), eksen="z", anahtar=None, dis_cap=None):
        """Düzgün çokgen prizma. anahtar: karşılıklı düz yüzler arası; dis_cap: köşelerden geçen çap."""
        if (anahtar is None) == (dis_cap is None):
            raise CizimHatasi("cokgen: anahtar veya dis_cap değerlerinden yalnızca biri verilmeli.")
        self._boyut(ad, anahtar or dis_cap, boy)
        n = self._yeni("Part::Prism", ad)
        n.Polygon = int(self.v(kenar))
        self._bagla(n, "Circumradius", f"({dis_cap})/2" if dis_cap else f"({anahtar})/2/cos(180/{n.Polygon})")
        self._bagla(n, "Height", boy)
        return self._yerlestir(n, konum, eksen)

    def _eskiz(self, ad, noktalar, donme):
        import Sketcher
        if len(noktalar) < 3:
            raise CizimHatasi(f"'{ad}': kapalı profil için en az 3 nokta gerekir.")
        s = self._yeni("Sketcher::SketchObject", ad + "_profil")
        s.Placement = App.Placement(_V(), donme)
        d = [(self.v(a), self.v(b)) for a, b in noktalar]
        n = len(d)
        for i in range(n):
            if _mt.dist(d[i], d[(i + 1) % n]) < 1e-6:
                raise CizimHatasi(f"'{ad}': {i + 1}. nokta sonrakiyle aynı.")
            s.addGeometry(Part.LineSegment(_V(*d[i], 0), _V(*d[(i + 1) % n], 0)))
        for i in range(n):
            s.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % n, 1))
        for i, cift in enumerate(noktalar):
            for tur, e, q in zip(("DistanceX", "DistanceY"), cift, d[i]):
                k = s.addConstraint(Sketcher.Constraint(tur, -1, 1, i, 1, q))
                if not isinstance(e, (int, float)) and self._adlar(e):
                    s.setExpression(f"Constraints[{k}]", self._fc(e))
                elif q:
                    self.sabitler.add(f"{ad}: {e}")
        self._hazir(s)
        s.Visibility = False
        return s

    def profil(self, ad, noktalar, boy, eksen="z", konum=(0, 0, 0)):
        """Kapalı çokgen profili (düz kenarlı) eksen yönünde uzatır.
        Noktalar: eksen z ise (x, y), eksen y ise (x, z), eksen x ise (y, z)."""
        donme = {"z": App.Rotation(), "y": App.Rotation(_V(1, 0, 0), 90), "x": App.Rotation(_V(1, 1, 1), 120)}[eksen]
        self._boyut(ad, boy)
        s = self._eskiz(ad, noktalar, donme)
        n = self._yeni("Part::Extrusion", ad)
        n.Base, n.DirMode, n.Solid = s, "Custom", True
        n.Dir = {"z": _V(0, 0, 1), "y": _V(0, 1, 0), "x": _V(1, 0, 0)}[eksen]
        self._bagla(n, "LengthFwd", boy)
        return self._yerlestir(n, konum)

    def dondur(self, ad, noktalar, eksen="z", konum=(0, 0, 0), aci=360):
        """(yarıçap, eksen boyunca konum) noktalarından oluşan kapalı profili eksen etrafında döndürür."""
        donme = {"z": App.Rotation(_V(1, 0, 0), 90), "y": App.Rotation(), "x": App.Rotation(_V(0, 1, 0), _V(0, 0, 1), _V(1, 0, 0), "ZXY") }[eksen]
        if eksen == "x":       # eskizin y ekseni dünya x eksenine gelir
            donme = App.Rotation(_V(0, 0, 1), _V(1, 0, 0), _V(0, 1, 0), "ZXY")
        if any(self.v(r) < -1e-9 for r, _ in noktalar):
            raise CizimHatasi(f"'{ad}': yarıçap eksi olamaz.")
        s = self._eskiz(ad, noktalar, donme)
        n = self._yeni("Part::Revolution", ad)
        n.Source, n.Solid = s, True
        n.Axis = {"z": _V(0, 0, 1), "y": _V(0, 1, 0), "x": _V(1, 0, 0)}[eksen]
        self._bagla(n, "Angle", aci) if not isinstance(aci, (int, float)) else setattr(n, "Angle", aci)
        return self._yerlestir(n, konum)

    # ------------------------------------------------------------ işlemler
    @staticmethod
    def _duz(l):
        out = []
        for x in l:
            out += Model._duz(x) if isinstance(x, (list, tuple)) else [x]
        return out

    def birlestir(self, ad, *nesneler):
        l = self._duz(nesneler)
        if len(l) < 2:
            raise CizimHatasi("birlestir: en az iki nesne gerekir.")
        n = self._yeni("Part::MultiFuse", ad)
        n.Shapes, n.Refine = l, True
        return self._gizle(n, l)

    def kesistir(self, ad, *nesneler):
        l = self._duz(nesneler)
        n = self._yeni("Part::MultiCommon", ad)
        n.Shapes, n.Refine = l, True
        return self._gizle(n, l)

    def cikar(self, ad, taban, *aletler):
        l = self._duz(aletler)
        once = taban.Shape.Volume
        if len(l) > 1:
            alet = self._yeni("Part::Compound", ad + "_aletler")
            alet.Links = l
            self._gizle(alet, l)
        else:
            alet = l[0]
        n = self._yeni("Part::Cut", ad)
        n.Base, n.Tool, n.Refine = taban, alet, True
        self._gizle(n, [taban, alet])
        for a in l:
            if a.Shape.common(taban.Shape).Volume < 1e-6:
                self.uyarilar.append(f"'{a.Label}' '{taban.Label}' parçasına değmiyor, hiçbir şey çıkarmadı.")
        if n.Shape.Volume < 1e-6 or once - n.Shape.Volume < 1e-6:
            raise CizimHatasi(f"'{ad}': çıkarma sonucu boş veya değişmemiş; konumları denetleyin.")
        return n

    def _gizle(self, n, l):
        self._hazir(n)
        for x in l:
            x.Visibility = False
        return n

    def _kopya(self, ad, nesne, yer):
        n = self._yeni("Part::Compound", ad)
        n.Links = [nesne]
        n.Placement = yer
        return n

    def dizi_dairesel(self, ad, nesne, adet, eksen="z", merkez=(0, 0, 0)):
        """Nesneyi eksen etrafında eşit aralıkla çoğaltır; liste döndürür (ilk öğe nesnenin kendisi)."""
        adet, yon = int(self.v(adet)), {"x": _V(1, 0, 0), "y": _V(0, 1, 0), "z": _V(0, 0, 1)}[eksen]
        mrk, out = _V(*[self.v(k) for k in merkez]), [nesne]
        for i in range(1, adet):
            r = App.Rotation(yon, 360.0 * i / adet)
            n = self._kopya(f"{ad}_{i + 1}", nesne, App.Placement(mrk - r.multVec(mrk), r))
            out.append(self._gizle(n, [nesne]))
        return out

    def dizi_dogrusal(self, ad, nesne, adet, adim):
        """adim: (x, y, z) ifadeleri; liste döndürür."""
        out = [nesne]
        for i in range(1, int(self.v(adet))):
            n = self._kopya(f"{ad}_{i + 1}", nesne, App.Placement())
            for k, e in zip("xyz", adim):
                self._bagla(n, f"Placement.Base.{k}", f"{i}*({e})")
            out.append(self._gizle(n, [nesne]))
        return out

    def _kenarlar(self, nesne, secim):
        s, bb = nesne.Shape, nesne.Shape.BoundBox
        kosul = secim if isinstance(secim, (list, tuple)) else [secim]

        def uyar(e, k):
            if callable(k):
                return bool(k(e))
            c, b = e.Curve, e.BoundBox
            if k == "hepsi":
                return True
            if k in ("x", "y", "z"):
                return c.TypeId == "Part::GeomLine" and abs(getattr(c.Direction, k)) > 0.9999
            if k in ("ust", "alt"):
                h = bb.ZMax if k == "ust" else bb.ZMin
                return abs(b.ZMin - h) < 1e-4 and abs(b.ZMax - h) < 1e-4
            if str(k).startswith("cap:"):
                return c.TypeId == "Part::GeomCircle" and abs(2 * c.Radius - self.v(k[4:])) < 1e-4
            raise CizimHatasi(f"Kenar seçimi anlaşılmadı: {k}. hepsi, x, y, z, ust, alt, cap:<ifade> veya fonksiyon olabilir.")
        # dikiş kenarları (tek yüze ait) yuvarlanamaz
        out = [i for i, e in enumerate(s.Edges, 1) if all(uyar(e, k) for k in kosul)
               and len([f for f in s.Faces if any(e.isSame(x) for x in f.Edges)]) > 1]
        if not out:
            raise CizimHatasi(f"'{nesne.Label}' üzerinde '{secim}' seçimine uyan kenar yok.")
        return out

    def _kenar_islemi(self, tur, ad, nesne, olcu, kenar):
        r = self.v(olcu)
        n = self._yeni(tur, ad)
        n.Base = nesne
        n.Edges = [(i, r, r) for i in self._kenarlar(nesne, kenar)]
        return self._gizle(n, [nesne])

    def yuvarla(self, ad, nesne, yaricap, kenar="hepsi"):
        return self._kenar_islemi("Part::Fillet", ad, nesne, yaricap, kenar)

    def pah(self, ad, nesne, uzunluk, kenar="hepsi"):
        return self._kenar_islemi("Part::Chamfer", ad, nesne, uzunluk, kenar)

    def parca(self, ad, nesne, malzeme="", adet=1, renk=None):
        """Çizime giren bitmiş parça. Malzeme verilmediyse boş bırakılır."""
        self.parcalar.append({"ad": str(ad), "nesne": nesne, "malzeme": malzeme, "adet": int(self.v(adet)),
                              "renk": renk or RENKLER[len(self.parcalar) % len(RENKLER)]})
        return nesne

    # ------------------------------------------------------------ teknik resim
    def gorunusler(self, *adlar):
        for a in adlar:
            if a not in YONLER:
                raise CizimHatasi(f"Görünüş yok: {a}. Seçenekler: {', '.join(YONLER)}")
            self.gorunus_l.append({"ad": a, "yon": a, "kesit": None})

    def kesit(self, harf, eksen, konum=0):
        """eksen yönüne dik düzlemle keser. Ölçülerde görünüş adı 'kesit_<harf>'."""
        self.gorunus_l.append({"ad": "kesit_" + harf, "yon": KESIT_YON[eksen], "kesit": (harf, eksen, konum)})

    def olcu(self, gorunus, p1, p2, deger=None, yon=None, taraf=None, on_ek=""):
        """İki model noktası arası ölçü. deger: beklenen parametre ifadesi. yon: yatay, dikey, hizali.
        taraf: ust, alt, sol, sag. on_ek: 'Ø' gibi."""
        self.olculer.append({"tur": "dogru", "g": gorunus, "p": [_V(*[self.v(k) for k in p]) for p in (p1, p2)],
                             "deger": deger, "yon": yon, "taraf": taraf, "on_ek": on_ek})

    def _daire(self, tur, gorunus, merkez, deger, adet, aci):
        self.olculer.append({"tur": tur, "g": gorunus, "p": [_V(*[self.v(k) for k in merkez])], "deger": deger,
                             "adet": int(self.v(adet)), "aci": aci})

    def cap(self, gorunus, merkez, deger, adet=1, aci=None):
        """Dairenin tam yuvarlak göründüğü görünüşte çap ölçüsü. adet: aynı delikten kaç tane."""
        self._daire("cap", gorunus, merkez, deger, adet, aci)

    def yaricap(self, gorunus, merkez, deger, adet=1, aci=None):
        self._daire("yaricap", gorunus, merkez, deger, adet, aci)

    def bolum_dairesi(self, gorunus, merkez, deger, aci=None):
        """Delik merkezlerinden geçen dairenin çapı; daire eksen çizgisiyle çizilir."""
        self._daire("bolum", gorunus, merkez, deger, 1, aci)

    def not_ekle(self, metin):
        self.notlar.append(str(metin))

    def eksik(self, metin):
        """Verilmeyen ve çizilmeyen bilgi; resme ve rapora yazılır."""
        if metin not in self.eksikler:
            self.eksikler.append(str(metin))

    # ------------------------------------------------------------ denetim
    def kontrol(self, ad, olculen, beklenen, tolerans=0.01):
        o, b = float(olculen), self.v(beklenen)
        self.kontroller.append({"ad": ad, "olculen": o, "beklenen": b, "durum": "tamam" if abs(o - b) <= tolerans else "hata"})

    def kontrol_silindir(self, nesne, cap, adet=1):
        """Bitmiş parçada verilen çapta kaç silindirik yüzey (delik, mil) olduğunu sayar."""
        d, eksenler = self.v(cap), set()
        for y in nesne.Shape.Faces:
            if y.Surface.TypeId == "Part::GeomCylinder" and abs(2 * y.Surface.Radius - d) < 0.01:
                eksenler.add(_eksen_anahtari(y.Surface))
        self.kontrol(f"Ø{_tr(d)} silindirik yüzey sayısı ({nesne.Label})", len(eksenler), adet)


def _eksen_anahtari(s):
    a = _V(s.Axis)
    if [c for c in a if abs(c) > 1e-6][0] < 0:
        a = a * -1
    c = s.Center - a * s.Center.dot(a)
    return tuple(round(x, 3) + 0.0 for x in (*a, *c))


# ==================================================================== görünüş
def _birim(t):
    v = _V(*t)
    return v.normalize()


class Gorunus:
    def __init__(self, m, tanim, kutu):
        self.m, self.ad, self.kesit = m, tanim["ad"], tanim["kesit"]
        self.etiket, *y = YONLER[tanim["yon"]]
        self.sag, self.yuk, self.dis = [_birim(k) for k in y]
        self.yon = tanim["yon"]
        self.izo = self.yon == "izo"
        self.mrk = kutu.Center
        self.yer = App.Placement(_V(), App.Rotation(self.sag, self.yuk, self.dis, "ZXY").inverted()).multiply(App.Placement(self.mrk * -1, App.Rotation()))
        self.tarama_yuz = []
        sekiller = []
        for i, p in enumerate(m.parcalar):
            s = p["nesne"].Shape.copy()
            if self.kesit:
                s = self._kes(s, kutu, i)
            sekiller.append(s)
        self._izdusum(sekiller)
        self._eksenler(sekiller)
        self.kutu = self._sinir(self.gorunen + self.gizli)

    def iz(self, p):
        q = self.yer.multVec(p)
        return (q.x, q.y)

    def _kes(self, s, kutu, i):
        harf, eksen, konum = self.kesit
        c = self.m.v(konum)
        i0 = "xyz".index(eksen)
        lo = [kutu.XMin - 10, kutu.YMin - 10, kutu.ZMin - 10]
        hi = [kutu.XMax + 10, kutu.YMax + 10, kutu.ZMax + 10]
        if not lo[i0] + 10 < c < hi[i0] - 10:
            raise CizimHatasi(f"Kesit {harf}: düzlem parçanın dışında ({eksen}={c:g}).")
        (lo if self.dis[i0] > 0 else hi)[i0] = c      # bakan taraftaki malzeme kaldırılır
        k = s.cut(Part.makeBox(*[b - a for a, b in zip(lo, hi)], _V(*lo)))
        for f in k.Faces:
            if f.Surface.TypeId == "Part::GeomPlane" and abs(abs(f.normalAt(0, 0)[i0]) - 1) < 1e-6 and abs(f.CenterOfMass[i0] - c) < 1e-5:
                g = f.copy()
                g.Placement = self.yer.multiply(g.Placement)
                self.tarama_yuz.append((i, g))
        return k

    def _izdusum(self, sekiller):
        import TechDraw
        s = Part.makeCompound(sekiller)
        s.Placement = self.yer.multiply(s.Placement)
        g = dict(zip("V V1 VN VO VI H H1 HN HO HI".split(), TechDraw.projectEx(s, _V(0, 0, 1))))
        al = lambda *k: [x for a in k for e in g[a].Edges for x in [_geo(e)] if x]
        self.gorunen = _ayikla(al("V", "VO"), [])
        self.ince = _ayikla(al("V1"), self.gorunen) if self.izo else []
        self.gizli = [] if self.izo or self.kesit else _ayikla(al("H", "HO"), self.gorunen)

    def _eksenler(self, sekiller):
        """Silindirik yüzeylerin eksen çizgileri: (dik) artı işareti veya (yatık) boydan çizgi."""
        self.arti, boydan, acilar = {}, {}, {}
        if self.izo:
            self.eksen = []
            return
        for s in sekiller:
            for f in s.Faces:
                if f.Surface.TypeId != "Part::GeomCylinder":
                    continue
                u0, u1, w0, w1 = f.ParameterRange
                k = (_eksen_anahtari(f.Surface), round(f.Surface.Radius, 3))
                t = acilar.setdefault(k, [0, []])
                t[0] += u1 - u0
                a, c = f.Surface.Axis, f.Surface.Center
                t[1] += [c + a * w0, c + a * w1]
        for (e, r), (aci, uc) in acilar.items():
            if aci < _mt.pi * (0.95 if self.kesit else 1.9):
                continue
            a = _V(*e[:3])
            n = [self.iz(p) for p in uc]
            if abs(a.dot(self.dis)) > 0.9999:
                k = (round(n[0][0], 3), round(n[0][1], 3))
                self.arti[k] = max(r, self.arti.get(k, 0))
            elif abs(a.dot(self.dis)) < 1e-4:
                boydan.setdefault(tuple(round(q, 2) for q in e), []).extend(n)
        self.eksen = [_uclar(l) for l in boydan.values()]

    @staticmethod
    def _sinir(geo):
        xs, ys = [], []
        for g in geo:
            for x, y in _noktalar(g):
                xs.append(x), ys.append(y)
        if not xs:
            raise CizimHatasi("Görünüşte hiç kenar yok; model boş olabilir.")
        return min(xs), min(ys), max(xs), max(ys)

    def en_yakin(self, p):
        """Noktanın görünen/gizli kenarlara uzaklığı ve en yakın kenar noktası."""
        en = (1e9, p)
        for g in self.gorunen + self.gizli:
            q = _yakin(g, p)
            d = _mt.dist(p, q)
            if d < en[0]:
                en = (d, q)
        return en


def _geo(e):
    """Kenarı 2B geometriye çevirir: ('c', p, q) çizgi, ('y', merkez, r, a0, a1) yay/daire, ('p', noktalar) eğri."""
    c = e.Curve
    if e.Length < 1e-5:
        return None
    if c.TypeId == "Part::GeomLine":
        p, q = e.valueAt(e.FirstParameter), e.valueAt(e.LastParameter)
        return ("c", (p.x, p.y), (q.x, q.y))
    n = [(p.x, p.y) for p in e.discretize(Number=max(8, min(120, int(e.Length / 2) + 24)))]
    u, w = _uclar(n)
    if _mt.dist(u, w) > 1e-6 and all(_sapma(p, u, w) < 1e-4 for p in n):
        return ("c", u, w)          # yandan görünen daire: düz çizgi
    d = _daire_bul(n)
    if d:
        (x, y), r = d
        if _mt.dist(n[0], n[-1]) < 1e-4:
            return ("y", (x, y), r, 0.0, 360.0)
        a = [_mt.degrees(_mt.atan2(q[1] - y, q[0] - x)) for q in (n[0], n[len(n) // 2], n[-1])]
        ileri = (a[1] - a[0]) % 360 < (a[2] - a[0]) % 360
        a0, a1 = (a[0], a[2]) if ileri else (a[2], a[0])
        return ("y", (x, y), r, a0 % 360, a0 % 360 + (a1 - a0) % 360)
    return ("p", n)


def _uclar(n):
    """Aynı doğru üzerindeki noktaların iki ucu (1e-15'lik yuvarlama farkları sırayı bozmasın)."""
    k = lambda p: (round(p[0], 5), round(p[1], 5))
    return min(n, key=k), max(n, key=k)


def _sapma(p, a, b):
    l = _mt.dist(a, b)
    return abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / l if l > 1e-9 else _mt.dist(p, a)


def _daire_bul(n):
    kapali = _mt.dist(n[0], n[-1]) < 1e-4
    (ax, ay), (bx, by), (cx, cy) = n[0], n[len(n) // 3], n[2 * len(n) // 3 if kapali else -1]
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-7:
        return None
    x = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) + (cx**2 + cy**2) * (ay - by)) / d
    y = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) + (cx**2 + cy**2) * (bx - ax)) / d
    r = _mt.dist((x, y), n[0])
    return ((x, y), r) if all(abs(_mt.dist((x, y), p) - r) < 1e-4 * max(1, r) for p in n) else None


def _noktalar(g, adim=6):
    if g[0] == "c":
        return [g[1], g[2]]
    if g[0] == "p":
        return g[1]
    _, (x, y), r, a0, a1 = g
    k = max(2, int((a1 - a0) / adim) + 1)
    return [(x + r * _mt.cos(_mt.radians(a0 + (a1 - a0) * i / k)), y + r * _mt.sin(_mt.radians(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]


def _yakin(g, p):
    if g[0] == "y":
        _, (x, y), r, a0, a1 = g
        a = _mt.degrees(_mt.atan2(p[1] - y, p[0] - x))
        if _mt.dist(p, (x, y)) > 1e-9 and (a - a0) % 360 <= a1 - a0 + 1e-6:
            return (x + r * _mt.cos(_mt.radians(a)), y + r * _mt.sin(_mt.radians(a)))
        n = _noktalar(g)
        return min((n[0], n[-1]), key=lambda q: _mt.dist(p, q))
    n = _noktalar(g)
    en = n[0]
    for a, b in zip(n, n[1:]):
        l2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = 0 if l2 < 1e-18 else max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / l2))
        q = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        if _mt.dist(p, q) < _mt.dist(p, en):
            en = q
    return en


def _ayikla(geo, ustte):
    """Üst üste binen kenarları atar: aynı doğru üzerindeki örtüşen parçalar ve aynı yaylar."""
    dogru, yaylar, out = {}, set(), []

    def cozumle(g):
        (ax, ay), (bx, by) = g[1], g[2]
        a = _mt.atan2(by - ay, bx - ax) % _mt.pi
        a = 0.0 if a > _mt.pi - 1e-7 else a
        u = (_mt.cos(a), _mt.sin(a))
        t = sorted((ax * u[0] + ay * u[1], bx * u[0] + by * u[1]))
        k = ax * -u[1] + ay * u[0]
        return (round(a, 4), round(k, 2) + 0.0), u, k, t

    def ykey(g):
        return tuple(round(q, 2) + 0.0 for q in (*g[1], g[2], g[3] % 360 if g[4] - g[3] < 359.9 else 0, g[4] - g[3]))

    for g in ustte:
        if g[0] == "c":
            k, _, _, t = cozumle(g)
            dogru.setdefault(k, []).append(t)
        elif g[0] == "y":
            yaylar.add(ykey(g))
            if g[4] - g[3] > 359.9:
                yaylar.add((*ykey(g)[:3], "tam"))
    for g in geo:
        if g[0] == "c":
            k, u, d, t = cozumle(g)
            kalan = [t]
            for a, b in dogru.get(k, []):
                kalan = [p for s, e in kalan for p in ((s, min(e, a)), (max(s, b), e)) if p[1] - p[0] > 1e-3]
            for a, b in kalan:
                out.append(("c", (a * u[0] - d * u[1], a * u[1] + d * u[0]), (b * u[0] - d * u[1], b * u[1] + d * u[0])))
            dogru.setdefault(k, []).append(t)
        elif g[0] == "y":
            y = ykey(g)
            if y in yaylar or (*y[:3], "tam") in yaylar:
                continue
            yaylar.add(y)
            out.append(g)
        else:
            out.append(g)
    return out


# ==================================================================== çizim ögeleri
class Cizim:
    """Kâğıt üzerinde mm cinsinden ögeler; y yukarı doğru."""

    def __init__(self):
        self.o = []

    def cizgi(self, k, *n, kimlik=None):
        self.o.append({"t": "cizgi", "k": k, "p": [list(q) for q in n], "id": kimlik})

    def daire(self, k, c, r, a0=0.0, a1=360.0):
        self.o.append({"t": "yay", "k": k, "c": list(c), "r": r, "a0": a0, "a1": a1, "id": None})

    def dolu(self, k, *n, kimlik=None):
        self.o.append({"t": "dolu", "k": k, "p": [list(q) for q in n], "id": kimlik})

    def yazi(self, x, y, s, h=3.5, hiza="sol", aci=0, kalin=False, renk="", kimlik=None):
        self.o.append({"t": "yazi", "k": "yazi", "x": x, "y": y, "s": str(s), "h": h, "hiza": hiza, "aci": aci,
                       "kalin": kalin, "renk": renk, "id": kimlik})

    def ok(self, uc, yon, kimlik=None, boy=3.0):
        """uc noktasını gösteren dolu ok; yon: okun baktığı birim yön."""
        a, b = (uc[0] - yon[0] * boy, uc[1] - yon[1] * boy), (-yon[1] * boy / 6, yon[0] * boy / 6)
        self.dolu("olcu", uc, (a[0] + b[0], a[1] + b[1]), (a[0] - b[0], a[1] - b[1]), kimlik=kimlik)

    def geo(self, k, g, f):
        if g[0] == "y":
            self.daire(k, f(g[1]), g[2] * f.olcek, g[3], g[4])
        else:
            self.cizgi(k, *[f(p) for p in (g[1:] if g[0] == "c" else g[1])])

    def sinir(self):
        n = []
        for o in self.o:
            if o["t"] == "yazi":
                n += _yazi_kutusu(o)
            elif o["t"] == "yay":
                n += _noktalar(("y", o["c"], o["r"], o["a0"], o["a1"]))
            else:
                n += o["p"]
        return min(p[0] for p in n), min(p[1] for p in n), max(p[0] for p in n), max(p[1] for p in n)

    def tasi(self, dx, dy):
        for o in self.o:
            if o["t"] == "yazi":
                o["x"], o["y"] = o["x"] + dx, o["y"] + dy
            elif o["t"] == "yay":
                o["c"] = [o["c"][0] + dx, o["c"][1] + dy]
            else:
                o["p"] = [[x + dx, y + dy] for x, y in o["p"]]
        return self


def _en(s, h):
    return len(s) * h * 0.62


def _yazi_kutusu(o):
    w = _en(o["s"], o["h"])
    x0 = {"sol": 0, "orta": -w / 2, "sag": -w}[o["hiza"]]
    a = _mt.radians(o["aci"])
    return [(o["x"] + x * _mt.cos(a) - y * _mt.sin(a), o["y"] + x * _mt.sin(a) + y * _mt.cos(a))
            for x, y in ((x0, -0.5), (x0 + w, -0.5), (x0 + w, o["h"]), (x0, o["h"]))]


class _Donusum:
    def __init__(self, olcek):
        self.olcek = olcek

    def __call__(self, p):
        return (p[0] * self.olcek, p[1] * self.olcek)


def _carpisir(kutu, c):
    """Yazı kutusu çizimdeki bir çizgiye veya yazıya değiyor mu?"""
    x0, y0, x1, y1 = min(p[0] for p in kutu) - .8, min(p[1] for p in kutu) - .8, max(p[0] for p in kutu) + .8, max(p[1] for p in kutu) + .8
    for o in c.o:
        n = _yazi_kutusu(o) if o["t"] == "yazi" else _noktalar(("y", o["c"], o["r"], o["a0"], o["a1"])) if o["t"] == "yay" else o["p"]
        if o["t"] == "yazi":
            if not (max(p[0] for p in n) < x0 or min(p[0] for p in n) > x1 or max(p[1] for p in n) < y0 or min(p[1] for p in n) > y1):
                return True
            continue
        for a, b in zip(n, n[1:]):
            t0, t1 = 0.0, 1.0       # Liang-Barsky kırpma
            for d, lo, hi, s in ((b[0] - a[0], x0, x1, a[0]), (b[1] - a[1], y0, y1, a[1])):
                if abs(d) < 1e-12:
                    if not lo <= s <= hi:
                        t0, t1 = 1, 0
                    continue
                u, w = sorted(((lo - s) / d, (hi - s) / d))
                t0, t1 = max(t0, u), min(t1, w)
            if t0 <= t1:
                return True
    return False


# ==================================================================== ölçüler
def olculeri_dogrula(m, gorunusler):
    """Her ölçüyü izdüşümdeki gerçek kenarlardan ölçer, parametreyle karşılaştırır."""
    g_ad = {g.ad: g for g in gorunusler}
    for i, o in enumerate(m.olculer, 1):
        g = g_ad.get(o["g"])
        if g is None:
            raise CizimHatasi(f"{i}. ölçü: '{o['g']}' adlı görünüş yok ({', '.join(g_ad)}).")
        if g.izo:
            raise CizimHatasi("İzometrik görünüşe ölçü konmaz.")
        bek = m.v(o["deger"]) if o["deger"] is not None else None
        o["varsayim"] = o["deger"] is not None and not isinstance(o["deger"], (int, float)) and any(m.par[n]["varsayim"] for n in m._adlar(o["deger"]))
        if o["tur"] == "dogru":
            uc = []
            for p in o["p"]:
                q = g.iz(p)
                d, y = g.en_yakin(q)
                if d > TOL:
                    raise CizimHatasi(f"{i}. ölçü ({o['g']}): nokta ({p.x:g}, {p.y:g}, {p.z:g}) bu görünüşte bir kenarın üzerinde değil "
                                      f"(en yakın kenar {d:.2f} mm uzakta). Delik merkezi için m.olcu yerine kenar noktası veya merkez_olcu kullanın.")
                uc.append(y)
            o["uc"] = uc
        elif o["tur"] == "merkez":
            uc = []
            for p in o["p"]:
                q = g.iz(p)
                if any(_mt.dist(q, k) < TOL for k in g.arti) or any(_sapma(q, *e) < TOL for e in g.eksen if _mt.dist(*e) > 1e-6):
                    uc.append(q)
                    continue
                d, y = g.en_yakin(q)
                if d > TOL:
                    raise CizimHatasi(f"{i}. ölçü ({o['g']}): nokta ({p.x:g}, {p.y:g}, {p.z:g}) bir delik merkezine veya kenara denk gelmiyor.")
                uc.append(y)
            o["uc"] = uc
        if "uc" in o:
            (ax, ay), (bx, by) = o["uc"]
            if o["yon"] is None:
                o["yon"] = "yatay" if abs(ay - by) < 1e-3 else "dikey" if abs(ax - bx) < 1e-3 else "hizali"
            olc = {"yatay": abs(ax - bx), "dikey": abs(ay - by), "hizali": _mt.dist(*o["uc"])}[o["yon"]]
        elif o["tur"] == "bolum":
            c = g.iz(o["p"][0])
            uz = [_mt.dist(k, c) for k in g.arti]
            if not [u for u in uz if u > TOL]:
                raise CizimHatasi(f"{i}. ölçü ({o['g']}): bölüm dairesi üzerinde delik merkezi yok.")
            r = min((u for u in uz if u > TOL), key=lambda u: abs(u - bek / 2))
            o["yay"], olc = ("y", c, r, 0.0, 360.0), 2 * r
        else:
            c = g.iz(o["p"][0])
            r = bek if o["tur"] == "yaricap" else bek / 2
            uy = [k for k in g.gorunen + g.gizli if k[0] == "y" and _mt.dist(k[1], c) < TOL]
            if not uy:
                raise CizimHatasi(f"{i}. ölçü ({o['g']}): bu merkezde daire veya yay yok.")
            k = min(uy, key=lambda k: abs(k[2] - r))
            o["yay"] = k
            olc = k[2] if o["tur"] == "yaricap" else 2 * k[2]
            if o["tur"] == "cap" and o["adet"] > 1:
                say = len({(round(q[1][0], 2), round(q[1][1], 2)) for q in g.gorunen + g.gizli if q[0] == "y" and abs(q[2] - k[2]) < 0.01})
                m.kontrol(f"Resimdeki Ø{_tr(olc)} daire sayısı ({o['g']})", say, o["adet"])
        o["olculen"] = olc
        ad = f"{ {'cap': 'Ø', 'bolum': 'Ø', 'yaricap': 'R'}.get(o['tur'], o.get('on_ek', '')) }{_tr(olc)} ({o['g']})"
        if bek is None:
            m.kontroller.append({"ad": "Ölçü " + ad, "olculen": olc, "beklenen": None, "durum": "uyari",
                                 "not": "beklenen değer (deger=) verilmedi"})
        else:
            m.kontrol(f"Ölçü {ad}: {o['deger']}", olc, bek)


def genel_olculer(m, gorunusler, kutu):
    """Dış boyut ölçülerinden eksik kalanı ekler."""
    var = [False] * 3
    boy = (kutu.XLength, kutu.YLength, kutu.ZLength)
    g_ad = {g.ad: g for g in gorunusler if not g.izo}
    for o in m.olculer:
        g = g_ad.get(o["g"])
        if g:
            for i in range(3):
                b = _V(*[1 if j == i else 0 for j in range(3)])
                yatay, dikey = abs(g.sag.dot(b)) > .99, abs(g.yuk.dot(b)) > .99
                if (yatay or dikey) and abs(o["olculen"] - boy[i]) < 0.01 and (o["tur"] == "cap" or o.get("yon") == ("yatay" if yatay else "dikey")):
                    var[i] = True
    ek = []
    for i in range(3):
        if var[i]:
            continue
        b = _V(*[1 if j == i else 0 for j in range(3)])
        for g in gorunusler:
            if g.izo:
                continue
            x0, y0, x1, y1 = g.kutu
            if abs(g.sag.dot(b)) > .99 and abs(x1 - x0 - boy[i]) < 0.01:
                uc, yon = [_uc(g, 0, x0), _uc(g, 0, x1)], "yatay"
            elif abs(g.yuk.dot(b)) > .99 and abs(y1 - y0 - boy[i]) < 0.01:
                uc, yon = [_uc(g, 1, y0), _uc(g, 1, y1)], "dikey"
            else:
                continue
            ek.append({"tur": "dogru", "g": g.ad, "uc": uc, "yon": yon, "taraf": None, "on_ek": "", "deger": None,
                       "olculen": boy[i], "varsayim": any(p["varsayim"] for p in m.par.values())
                       and not any(abs(p["deger"] - boy[i]) < 0.01 and not p["varsayim"] for p in m.par.values()), "genel": True})
            break
    m.olculer += ek


def _uc(g, i, d):
    """Görünüş sınırına değen kenar noktası."""
    return min((p for k in g.gorunen + g.gizli for p in _noktalar(k, 1)), key=lambda p: (round(abs(p[i] - d), 4), p[1 - i]))


def gorunus_ciz(m, g, olcek, gorunusler, tarama=True):
    c, f = Cizim(), _Donusum(olcek)
    if tarama:
        for i, yuz in g.tarama_yuz:
            _tara(c, yuz, f, 45 if i % 2 == 0 else 135, 2.5 + 0.7 * (i // 2))
    for k in g.gizli:
        c.geo("gizli", k, f)
    for k in g.ince:
        c.geo("tarama", k, f)
    for k in g.gorunen:
        c.geo("gorunen", k, f)
    for (x, y), r in g.arti.items():
        (px, py), t = f((x, y)), r * olcek + 3
        c.cizgi("eksen", (px - t, py), (px + t, py))
        c.cizgi("eksen", (px, py - t), (px, py + t))
    for a, b in g.eksen:
        a, b = f(a), f(b)
        l = _mt.dist(a, b)
        if l > 1e-6:
            u = ((b[0] - a[0]) / l * 3, (b[1] - a[1]) / l * 3)
            c.cizgi("eksen", (a[0] - u[0], a[1] - u[1]), (b[0] + u[0], b[1] + u[1]))
    # kesit düzlemi izi: x ve z düzlemi ön görünüşte, y düzlemi üst görünüşte
    for d in gorunusler:
        if d.kesit and d is not g and not g.kesit and not g.izo:
            harf, eksen, konum = d.kesit
            if g.yon != {"x": "on", "z": "on", "y": "ust"}[eksen] and not (
                    g.yon == {"x": "ust", "z": "sol", "y": "sol"}[eksen] and not any(k.yon == {"x": "on", "z": "on", "y": "ust"}[eksen] and not k.kesit for k in gorunusler)):
                continue
            p = _V(g.mrk)
            setattr(p, eksen, m.v(konum))
            q, (x0, y0, x1, y1) = f(g.iz(p)), [k * olcek for k in g.kutu]
            bak = d.dis * -1
            by = (bak.dot(g.sag), bak.dot(g.yuk))
            dikey = abs(by[0]) > 0.5
            uclar = ((q[0], y0 - 5), (q[0], y1 + 5)) if dikey else ((x0 - 5, q[1]), (x1 + 5, q[1]))
            c.cizgi("kesit", *uclar)
            for u, s in zip(uclar, (-1, 1)):
                w = (u[0] + by[0] * 6, u[1] + by[1] * 6)
                c.cizgi("gorunen", u, w)
                c.ok(w, by)
                if dikey:
                    c.yazi(u[0] - by[0] * 3, u[1] + (0.5 if s > 0 else -4.5), harf, 5, "orta", kalin=True)
                else:
                    c.yazi(u[0] + s * 3, u[1] - by[1] * 3 - 2, harf, 5, "orta", kalin=True)
    benim = [o for o in m.olculer if o["g"] == g.ad]
    for o in benim:
        if o["tur"] == "bolum":
            c.geo("eksen", o["yay"], f)
    _dogrusal(c, g, [o for o in benim if "uc" in o], f)
    for o in benim:
        if "uc" not in o:
            _oklu(c, g, o, f)
    x0, y0, x1, y1 = c.sinir()
    if g.kesit or g.yon not in ("on", "ust", "sol", "izo"):
        c.yazi((g.kutu[0] + g.kutu[2]) / 2 * olcek, y1 + 3, f"KESİT {g.kesit[0]}-{g.kesit[0]}" if g.kesit else g.etiket, 4, "orta", kalin=True)
    return c


def _tara(c, yuz, f, aci, aralik):
    b, a = yuz.BoundBox, _mt.radians(aci)
    u, n = (_mt.cos(a), _mt.sin(a)), (-_mt.sin(a), _mt.cos(a))
    mx, my, r = b.Center.x, b.Center.y, b.DiagonalLength / 2 + 1
    adim = max(aralik / f.olcek, 2 * r / 400)
    mk = mx * n[0] + my * n[1]                       # komşu yüzlerde çizgiler aynı hizada kalsın
    l = []
    for i in range(int(_mt.floor((mk - r) / adim)), int(_mt.ceil((mk + r) / adim)) + 1):
        d = i * adim - mk
        o = (mx + n[0] * d, my + n[1] * d)
        l.append(Part.makeLine(_V(o[0] - u[0] * r, o[1] - u[1] * r, b.ZMin), _V(o[0] + u[0] * r, o[1] + u[1] * r, b.ZMin)))
    for e in yuz.common(Part.makeCompound(l)).Edges:
        p, q = e.Vertexes[0].Point, e.Vertexes[-1].Point
        c.cizgi("tarama", f((p.x, p.y)), f((q.x, q.y)))


def _metin(o):
    if o["tur"] in ("cap", "bolum"):
        s = "Ø" + _tr(o["olculen"])
    elif o["tur"] == "yaricap":
        s = "R" + _tr(o["olculen"])
    else:
        s = o["on_ek"] + _tr(o["olculen"])
    return (f"{o['adet']}x " if o.get("adet", 1) > 1 else "") + s + ("*" if o["varsayim"] else "")


def _dogrusal(c, g, olculer, f):
    kx0, ky0, kx1, ky1 = c.sinir()
    x0, y0, x1, y1 = [k * f.olcek for k in g.kutu]
    # eksen uçları kutudan taşsa da ölçüler onların dışında başlasın
    dis = {"alt": min(ky0, y0), "ust": max(ky1, y1), "sol": min(kx0, x0), "sag": max(kx1, x1)}
    kat = {t: [] for t in dis}
    for o in sorted(olculer, key=lambda o: o["olculen"]):
        a, b = [f(p) for p in o["uc"]]
        kim = "d%d" % id(o)
        o["kimlik"] = kim
        metin, h = _metin(o), 3.5
        if o["yon"] == "hizali":
            l = _mt.dist(a, b)
            u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
            n = (-u[1], u[0])
            orta = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            mrk = ((x0 + x1) / 2, (y0 + y1) / 2)
            if (orta[0] - mrk[0]) * n[0] + (orta[1] - mrk[1]) * n[1] < 0:
                n = (-n[0], -n[1])
            p, q = [(k[0] + n[0] * 9, k[1] + n[1] * 9) for k in (a, b)]
            e = n
        else:
            yatay = o["yon"] == "yatay"
            i = 0 if yatay else 1
            t = o["taraf"] or ("alt" if yatay else "sol")
            if t not in (("alt", "ust") if yatay else ("sol", "sag")):
                raise CizimHatasi(f"{o['yon']} ölçünün tarafı '{t}' olamaz.")
            s = -1 if t in ("alt", "sol") else 1
            w = max(0, _en(metin, h) + 2 - abs(b[i] - a[i])) + 1
            ara = (min(a[i], b[i]) - w, max(a[i], b[i]) + w)
            k = next((k for k in range(99) if all(ara[1] <= u or ara[0] >= v for kk, u, v in kat[t] if kk == k)), 0)
            kat[t].append((k, *ara))
            y = dis[t] + s * (7 + 8 * k)
            p, q = ((a[0], y), (b[0], y)) if yatay else ((y, a[1]), (y, b[1]))
            e = (0, s) if yatay else (s, 0)
            u = (1, 0) if yatay else (0, 1)
            if (q[0] - p[0]) * u[0] + (q[1] - p[1]) * u[1] < 0:
                a, b, p, q = b, a, q, p
        for k, j in ((a, p), (b, q)):
            if _mt.dist(k, j) > 1.2:
                c.cizgi("olcu", (k[0] + e[0], k[1] + e[1]), (j[0] + e[0] * 2, j[1] + e[1] * 2), kimlik=kim)
        o["cizgi"] = (a, b, p, q)
        dar = _mt.dist(p, q) < 8
        if dar:
            c.cizgi("olcu", (p[0] - u[0] * 7, p[1] - u[1] * 7), (q[0] + u[0] * 7, q[1] + u[1] * 7), kimlik=kim)
        else:
            c.cizgi("olcu", p, q, kimlik=kim)
        c.ok(p, u if dar else (-u[0], -u[1]), kim)
        c.ok(q, (-u[0], -u[1]) if dar else u, kim)
        aci = _mt.degrees(_mt.atan2(u[1], u[0]))
        if aci > 90.01 or aci <= -89.99:
            aci += 180
        r = _mt.radians(aci)
        orta = [(p[k] + q[k]) / 2 for k in (0, 1)]
        if _mt.dist(p, q) < _en(metin, h) + 1 and o["yon"] != "hizali":      # sığmayan yazı ölçünün dışına
            orta = [q[k] + u[k] * (8 + _en(metin, h) / 2) for k in (0, 1)]
            c.cizgi("olcu", q, (orta[0] + u[0] * _en(metin, h) / 2, orta[1] + u[1] * _en(metin, h) / 2), kimlik=kim)
        c.yazi(orta[0] - _mt.sin(r) * 1, orta[1] + _mt.cos(r) * 1, metin, h, "orta", aci, kimlik=kim)


def _oklu(c, g, o, f):
    """Çap ve yarıçap: dairenin üzerinden dışarı çıkan kılavuz çizgi. Boş yer arar."""
    _, mr, r, a0, a1 = o["yay"]
    m0, r = f(mr), r * f.olcek
    x0, y0, x1, y1 = [k * f.olcek for k in g.kutu]
    metin, h = _metin(o), 3.5
    w = _en(metin, h)
    acilar = [o["aci"]] if o.get("aci") is not None else [45, 30, 60, 135, 150, 120, 15, 75, 165, 105, 315, 330, 300, 225, 210, 240, 285, 255]
    acilar = [a for a in acilar if (a - a0) % 360 <= a1 - a0 + 1e-6] or [(a0 + a1) / 2 % 360]
    en = None
    for uz in (0, 6, 12, 18):
        for a in acilar:
            d = (_mt.cos(_mt.radians(a)), _mt.sin(_mt.radians(a)))
            uc = (m0[0] + d[0] * r, m0[1] + d[1] * r)
            t = [((x1 if d[0] > 0 else x0) - uc[0]) / d[0] if abs(d[0]) > 1e-6 else 1e9, ((y1 if d[1] > 0 else y0) - uc[1]) / d[1] if abs(d[1]) > 1e-6 else 1e9]
            l = max(0, min(t)) + 9 + uz
            dirs = (uc[0] + d[0] * l, uc[1] + d[1] * l)
            s = 1 if d[0] >= 0 else -1
            son = (dirs[0] + s * (w + 2), dirs[1])
            kutu = [(min(dirs[0], son[0]), dirs[1]), (max(dirs[0], son[0]), dirs[1] + 1 + h)]
            en = en or (d, uc, dirs, s, son)
            if not _carpisir(kutu, c):
                en = (d, uc, dirs, s, son)
                break
        else:
            continue
        break
    d, uc, dirs, s, son = en
    o["yazi_yer"] = (dirs[0] + s * (w / 2 + 1), dirs[1] + 2)
    if o["tur"] in ("cap", "bolum") and r > 6:       # büyük dairede ölçü çizgisi merkezden geçer
        kar = (m0[0] - d[0] * r, m0[1] - d[1] * r)
        c.cizgi("olcu", kar, dirs, son)
        c.ok(kar, (-d[0], -d[1]))
        c.ok(uc, d)
    else:
        c.cizgi("olcu", uc, dirs, son)
        c.ok(uc, (-d[0], -d[1]))
    c.yazi(dirs[0] + s * 1, dirs[1] + 1, metin, h, "sol" if s > 0 else "sag")


# ==================================================================== kâğıt
def _sar(s, n):
    out, sat = [], ""
    for k in str(s).split():
        if sat and len(sat) + len(k) + 1 > n:
            out.append(sat)
            sat = "  " + k
        else:
            sat = (sat + " " + k).strip() if sat.strip() else sat + k
    return out + [sat] if sat else out


def _not_satirlari(m, gen):
    n = int(gen / (2.8 * 0.56))
    out = []

    def bolum(baslik, l):
        if l:
            out.append((baslik, True, ""))
            for x in l:
                out.extend((s, False, "") for s in _sar(x, n))

    if len(m.parcalar) > 1 or any(p["adet"] > 1 for p in m.parcalar):
        bolum("PARÇA LİSTESİ", [f"{i}. {p['ad']}  -  {p['adet']} adet  -  malzeme: {p['malzeme'] or 'belirtilmedi'}" for i, p in enumerate(m.parcalar, 1)])
    bolum("* VARSAYILAN ÖLÇÜLER (onaylanmalı)", [f"{a} = {_tr(p['deger'])} {p['birim']}  {p['aciklama']}" for a, p in m.par.items() if p["varsayim"]])
    bolum("VERİLMEYEN, ÇİZİLMEYEN BİLGİLER", ["- " + e for e in m.eksikler])
    bolum("NOTLAR", [f"{i}. {s}" for i, s in enumerate(m.notlar, 1)])
    return out


def _antet(c, m, bilgi, x1, y0, olcek, kagit):
    """Sağ alt köşede 170 x 42 mm antet."""
    g, y = 170, 42
    x0 = x1 - g
    c.cizgi("cerceve", (x0, y0), (x1, y0), (x1, y0 + y), (x0, y0 + y), (x0, y0))
    for h in (8, 16, 24, 34):
        c.cizgi("antet", (x0, y0 + h), (x1, y0 + h))
    for x, a, b in ((100, 0, 24), (50, 0, 8), (135, 0, 16), (50, 8, 16)):
        c.cizgi("antet", (x0 + x, y0 + a), (x0 + x, y0 + b))
    c.yazi(x0 + g / 2, y0 + 36.6, "DENETİM HATALI - BU RESMİ KULLANMAYIN" if any(k["durum"] == "hata" for k in m.kontroller)
           else "TASLAK - ÜRETİMDEN ÖNCE MÜHENDİS KONTROLÜ GEREKİR", 3.5, "orta", kalin=True, renk="#b00020")
    ad = str(bilgi.get("baslik") or bilgi.get("ad") or "Parça")
    c.yazi(x0 + 3, y0 + 26.8, ad[:60], min(5, 160 / max(1, len(ad[:60])) / 0.62), kalin=True)
    olc = f"{_tr(olcek)}:1" if olcek >= 1 else f"1:{_tr(1 / olcek)}"
    tek = m.parcalar[0]["malzeme"] if len(m.parcalar) == 1 else "listeye bakın"
    for x, yy, b, s in ((3, 16, "Resim no", bilgi.get("resim_no") or "-"), (103, 16, "Malzeme", tek or "belirtilmedi"),
                        (3, 8, "Ölçek", olc), (53, 8, "Kâğıt / birim", f"{kagit} / mm"), (103, 8, "Tarih", _dt.date.today().strftime("%d.%m.%Y")),
                        (138, 8, "Genel tolerans", bilgi.get("tolerans") or "belirtilmedi"), (3, 0, "Çizen", "NogAi Studio"),
                        (53, 0, "Kontrol", bilgi.get("kontrol") or ""), (103, 0, "Onay", "")):
        c.yazi(x0 + x, y0 + yy + 5.3, b, 1.8)
        c.yazi(x0 + x, y0 + yy + 1.3, str(s)[:34], 2.8 if len(str(s)) < 20 else 2.2)
    # birinci açı izdüşüm simgesi: kesik koni ve iki daire
    k = (x0 + 146, y0 + 4)
    c.cizgi("gorunen", (k[0] - 4, k[1] - 1.3), (k[0] + 2, k[1] - 2.6), (k[0] + 2, k[1] + 2.6), (k[0] - 4, k[1] + 1.3), (k[0] - 4, k[1] - 1.3))
    c.daire("gorunen", (k[0] + 9, k[1]), 2.6)
    c.daire("gorunen", (k[0] + 9, k[1]), 1.3)
    c.cizgi("eksen", (k[0] - 6, k[1]), (k[0] + 13, k[1]))


def yerlestir(m, gorunusler, bilgi):
    """En büyük uygun ölçekle kâğıda yerleştirir. Kâğıt verilmediyse A4'ten başlayıp büyütür."""
    yuva, artan = {}, 0
    for g in gorunusler:
        y = YUVA.get(g.yon)
        if y is None or y in yuva:
            y = (artan % 2, 2 + artan // 2)
            artan += 1
        yuva[y] = g
    istenen = str(bilgi.get("kagit") or "").upper()
    adaylar = [k for k in KAGITLAR if k[0] == istenen] or KAGITLAR
    zorla = bilgi.get("olcek")
    bellek, son = {}, None
    boyut = max(max(g.kutu[2] - g.kutu[0], g.kutu[3] - g.kutu[1]) for g in gorunusler)
    for ad, W, H in adaylar:
        serit_g = W - 30 - 170 - 6
        notlar = _not_satirlari(m, max(60, serit_g))
        serit = max(42, len(notlar) * 4.2 + 3)
        for olcek in [float(zorla)] if zorla else OLCEKLER:
            if olcek not in bellek:
                ciz = {y: gorunus_ciz(m, g, olcek, gorunusler, tarama=False).sinir() for y, g in yuva.items()}
                sut = {s: (min(ciz[y][0] for y in ciz if y[1] == s), max(ciz[y][2] for y in ciz if y[1] == s)) for s in sorted({y[1] for y in ciz})}
                sat = {s: (min(ciz[y][1] for y in ciz if y[0] == s), max(ciz[y][3] for y in ciz if y[0] == s)) for s in sorted({y[0] for y in ciz})}
                bellek[olcek] = (sut, sat)
            sut, sat = bellek[olcek]
            ara = 12
            gx = sum(b - a for a, b in sut.values()) + ara * (len(sut) - 1)
            gy = sum(b - a for a, b in sat.values()) + ara * (len(sat) - 1)
            aw, ah = W - 30 - 8, H - 20 - serit - 8
            if serit_g < 60 and notlar:
                continue
            if gx <= aw and gy <= ah or (zorla and ad == adaylar[-1][0]):
                son = (ad, W, H, olcek, sut, sat, gx, gy, aw, ah, serit, notlar, serit_g)
                if istenen or zorla or boyut * olcek >= 45 or ad == "A3":
                    break
                son = (*son, "kucuk")
                break
        else:
            continue
        if len(son) == 13:
            break
        son_kucuk, son = son[:13], None         # çizim A4'te çok küçük kaldı, bir büyük kâğıdı dene
        yedek = son_kucuk
    if son is None:
        try:
            son = yedek
        except UnboundLocalError:
            raise CizimHatasi("Görünüşler kâğıda sığmadı; daha büyük kâğıt (kagit='A2') seçin.") from None
    ad, W, H, olcek, sut, sat, gx, gy, aw, ah, serit, notlar, serit_g = son
    if zorla and (gx > aw or gy > ah):
        m.uyarilar.append(f"{_tr(olcek)} ölçek {ad} kâğıda sığmıyor.")
    c = Cizim()
    c.cizgi("cerceve", (20, 10), (W - 10, 10), (W - 10, H - 10), (20, H - 10), (20, 10))
    _antet(c, m, bilgi, W - 10, 10, olcek, ad)
    y = 10 + serit - 4
    for s, kalin, renk in notlar:
        c.yazi(24, y, s, 2.8, kalin=kalin, renk=renk)
        y -= 4.2
    sablon = Cizim()
    sablon.o = _json.loads(_json.dumps(c.o))
    # sütun/satır merkezleri: görünüşler birbiriyle hizalı kalır
    ox, x = {}, 20 + 4 + (aw - gx) / 2
    for s, (a, b) in sut.items():
        ox[s], x = x - a, x + b - a + ara
    oy, y = {}, H - 10 - 4 - (ah - gy) / 2
    for s, (a, b) in sat.items():
        oy[s], y = y - b, y - (b - a) - ara
    yerler = {}
    for (s, k), g in yuva.items():
        c.o += gorunus_ciz(m, g, olcek, gorunusler).tasi(ox[k], oy[s]).o
        yerler[g.ad] = (ox[k], oy[s])
    return c, sablon, {"kagit": ad, "g": W, "y": H, "olcek": olcek, "yerler": yerler}


def svg_yaz(c, W, H, ozel=""):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:freecad="https://www.freecad.org/wiki/index.php?title=Svg_Namespace" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">',
           '' if ozel else f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
           '<g fill="none" stroke="#000000" stroke-linecap="round" stroke-linejoin="round" font-family="Arial, Liberation Sans, DejaVu Sans, sans-serif">']
    n = lambda v: f"{v:.3f}".rstrip("0").rstrip(".")
    for o in c.o:
        kal, tire = KALEM[o["k"]]
        st = f'stroke-width="{kal}"' + (f' stroke-dasharray="{tire}" stroke-linecap="butt"' if tire else "")
        if o["t"] == "cizgi":
            out.append(f'<path d="M{" L".join(f"{n(x)} {n(H - y)}" for x, y in o["p"])}" {st}/>')
        elif o["t"] == "dolu":
            out.append(f'<path d="M{" L".join(f"{n(x)} {n(H - y)}" for x, y in o["p"])}Z" fill="#000000" stroke="none"/>')
        elif o["t"] == "yay":
            x, y, r = *o["c"], o["r"]
            if o["a1"] - o["a0"] > 359.9:
                out.append(f'<circle cx="{n(x)}" cy="{n(H - y)}" r="{n(r)}" {st}/>')
            else:
                a, b = _mt.radians(o["a0"]), _mt.radians(o["a1"])
                out.append(f'<path d="M{n(x + r * _mt.cos(a))} {n(H - y - r * _mt.sin(a))} A{n(r)} {n(r)} 0 {int(o["a1"] - o["a0"] > 180)} 0 '
                           f'{n(x + r * _mt.cos(b))} {n(H - y - r * _mt.sin(b))}" {st}/>')
        else:
            x, y = o["x"], H - o["y"]
            don = f' transform="rotate({n(-o["aci"])} {n(x)} {n(y)})"' if o["aci"] else ""
            out.append(f'<text x="{n(x)}" y="{n(y)}" font-size="{n(o["h"] * 1.35)}" text-anchor="{ {"sol": "start", "orta": "middle", "sag": "end"}[o["hiza"]] }" '
                       f'fill="{o["renk"] or "#000000"}" stroke="none"{" font-weight=" + chr(34) + "bold" + chr(34) if o["kalin"] else ""}{don}>{_esc(o["s"])}</text>')
    return "\n".join(out + ["</g>", "</svg>"])


# ==================================================================== FreeCAD teknik resim sayfası
def techdraw_sayfasi(m, gorunusler, sablon, yer, klasor):
    """FCStd içine düzenlenebilir TechDraw sayfası koyar ve ölçülerini bizimkilerle karşılaştırır."""
    doc = m.doc
    yol = _os.path.join(klasor, "_sablon.svg")
    with open(yol, "w", encoding="utf-8") as d:
        d.write(svg_yaz(sablon, yer["g"], yer["y"], "sablon"))
    sayfa, t = doc.addObject("TechDraw::DrawPage", "TeknikResim"), doc.addObject("TechDraw::DrawSVGTemplate", "Sablon")
    t.Template, sayfa.Template = yol, t
    kaynak, gd = [p["nesne"] for p in m.parcalar], {}
    for g in sorted(gorunusler, key=lambda g: bool(g.kesit)):
        if g.kesit:
            taban = next((gd[k.ad] for k in gorunusler if not k.kesit and not k.izo and abs(k.dis.dot(g.dis)) < 0.01), None)
            if taban is None:
                m.uyarilar.append(f"FreeCAD sayfasına {g.ad} eklenemedi (dik bir görünüş yok).")
                continue
            v = doc.addObject("TechDraw::DrawViewSection", _ascii(g.ad))
            v.BaseView = taban
            p = _V(g.mrk)
            setattr(p, g.kesit[1], m.v(g.kesit[2]))
            v.SectionOrigin, v.SectionNormal, v.SectionSymbol = p, g.dis, g.kesit[0]
            v.SectionDirection = "Aligned"
        else:
            v = doc.addObject("TechDraw::DrawViewPart", _ascii(g.ad))
        v.Label = g.etiket if not g.kesit else f"Kesit {g.kesit[0]}-{g.kesit[0]}"
        v.Source, v.Direction, v.XDirection = kaynak, g.dis, g.sag
        sayfa.addView(v)
        v.ScaleType, v.Scale = "Custom", yer["olcek"]
        if not g.kesit:
            v.HardHidden = not g.izo
        v.X, v.Y = yer["yerler"][g.ad]
        gd[g.ad] = v
    doc.recompute()
    fark = bolum = 0
    for i, o in enumerate(m.olculer, 1):
        g, v = next(k for k in gorunusler if k.ad == o["g"]), gd.get(o["g"])
        if v is None:
            continue
        # görünüşün merkezi TechDraw'da kaymış olabilir: sınır kutularını çakıştır
        if o["tur"] == "bolum":       # FreeCAD'de karşılığı olan bir kenar yok
            bolum += 1
            continue
        if "uc" in o:
            adlar = [_tepe(v, g, p) for p in o["uc"]]
        else:
            adlar = [_yay(v, g, o["yay"])]
        if None in adlar or len(set(adlar)) != len(adlar):
            fark += 1
            continue
        d = doc.addObject("TechDraw::DrawViewDimension", f"Olcu{i}")
        d.Type = {"cap": "Diameter", "yaricap": "Radius"}.get(o["tur"]) or {"yatay": "DistanceX", "dikey": "DistanceY", "hizali": "Distance"}[o["yon"]]
        d.MeasureType = "Projected"
        d.References2D = [(v, a) for a in adlar]
        sayfa.addView(d)
        doc.recompute()
        ham = d.getRawValue()
        if abs(ham - o["olculen"]) > 0.01:
            doc.removeObject(d.Name)
            fark += 1
            continue
        s = _metin({**o, "olculen": 0}).split("0")[0]
        d.FormatSpec = f"{s}%.{'2' if abs(ham - round(ham, 0)) > 0.004 else '0'}f" + ("*" if o["varsayim"] else "")
        if "cizgi" in o or "yazi_yer" in o:
            p, q = o["cizgi"][2:] if "cizgi" in o else (o["yazi_yer"], o["yazi_yer"])
            mx, my, _ = _merkez(v, g)
            d.X, d.Y = (p[0] + q[0]) / 2 - mx * yer["olcek"], (p[1] + q[1]) / 2 - my * yer["olcek"]
    if fark:
        m.uyarilar.append(f"FreeCAD içindeki TeknikResim sayfasında {fark} ölçü kurulamadı; PDF, SVG ve DXF'teki ölçüler tamdır.")
    doc.recompute()
    return len(m.olculer) - fark - bolum


_MRK = {}


def _merkez(v, g):
    """TechDraw görünüşünün sıfır noktasının bizim koordinatlardaki yeri ve kenarların çizildiği ölçek."""
    if v.Name not in _MRK:
        n = [(p.x, p.y) for _, e in _adli(v.getEdgeBySelection, "Edge") for p in e.discretize(60)]
        x0, x1, y0, y1 = min(p[0] for p in n), max(p[0] for p in n), min(p[1] for p in n), max(p[1] for p in n)
        k0, k1, k2, k3 = g.kutu
        o = (x1 - x0) / (k2 - k0) if k2 - k0 > k3 - k1 else (y1 - y0) / (k3 - k1)
        _MRK[v.Name] = ((k0 + k2) / 2 - (x0 + x1) / 2 / o, (k1 + k3) / 2 - (y0 + y1) / 2 / o, o)
    return _MRK[v.Name]


def _adli(al, tur):
    """TechDraw'un 'Edge3' gibi adla verdiği ögeler (gizli kenarlar dahil; sıra görünen listesinden farklıdır)."""
    for i in range(3000):
        try:
            x = al(f"{tur}{i}")
        except Exception:
            return
        if x is None:
            return
        yield f"{tur}{i}", x


def _tepe(v, g, p):
    mx, my, o = _merkez(v, g)
    x, y = p[0] - mx, p[1] - my

    def bul():
        for ad, t in _adli(v.getVertexBySelection, "Vertex"):
            t = getattr(t, "Point", t)
            if _mt.hypot(t.x / o - x, t.y / o - y) < 0.02:
                return ad
    for isaret in (0, -1, 1):       # yardımcı noktada y yönü sürüme göre değişebilir
        if isaret:
            v.makeCosmeticVertex(_V(x, isaret * y, 0))
            v.Document.recompute()
        ad = bul()
        if ad:
            return ad
    return None


def _yay(v, g, yay):
    mx, my, o = _merkez(v, g)
    for ad, e in _adli(v.getEdgeBySelection, "Edge"):
        k = _geo(e)
        if k and k[0] == "y" and abs(k[2] / o - yay[2]) < 0.01 and _mt.hypot(k[1][0] / o - yay[1][0] + mx, k[1][1] / o - yay[1][1] + my) < 0.05:
            return ad
    return None


# ==================================================================== akış
def _merkez_olcu(self, gorunus, p1, p2, deger=None, yon=None, taraf=None):
    """Delik merkezleri veya merkez ile kenar arası ölçü."""
    self.olcu(gorunus, p1, p2, deger, yon, taraf)
    self.olculer[-1]["tur"] = "merkez"


Model.merkez_olcu = _merkez_olcu


def _uret(klasor, bilgi, parametreler, eksikler, modelle):
    ad = _ascii(bilgi.get("ad") or "parca")
    for eski in [n for n, d in App.listDocuments().items() if n == ad]:
        App.closeDocument(eski)
    doc = App.newDocument(ad)
    _MRK.clear()
    m = Model(doc, parametreler, bilgi, eksikler)
    _yaz("Model kuruluyor...")
    modelle(m)
    doc.recompute()
    if not m.parcalar:
        raise CizimHatasi("modelle(m) içinde m.parca(...) ile en az bir parça tanımlanmalı.")
    parcalar = []
    for p in m.parcalar:
        s = p["nesne"].Shape
        sorun = [t for t, k in (("geometri geçersiz", not s.isValid()), ("katı yok", not s.Solids), ("hacim sıfır", s.Volume <= 1e-6)) if k]
        m.kontroller.append({"ad": f"'{p['ad']}' geçerli katı model", "olculen": None, "beklenen": None, "durum": "hata" if sorun else "tamam", "not": ", ".join(sorun)})
        if len(s.Solids) > 1:
            m.uyarilar.append(f"'{p['ad']}' birbirine değmeyen {len(s.Solids)} katıdan oluşuyor.")
        b = s.BoundBox
        parcalar.append({"ad": p["ad"], "malzeme": p["malzeme"], "adet": p["adet"], "renk": list(p["renk"]), "hacim_mm3": s.Volume,
                         "yuzey_mm2": s.Area, "boyut_mm": [b.XLength, b.YLength, b.ZLength]})
        p["nesne"].Visibility = True
        if App.GuiUp:
            p["nesne"].ViewObject.ShapeColor = tuple(p["renk"])
    for i, a in enumerate(m.parcalar):
        for b in m.parcalar[i + 1:]:
            if a["nesne"].Shape.BoundBox.intersect(b["nesne"].Shape.BoundBox):
                v = a["nesne"].Shape.common(b["nesne"].Shape).Volume
                if v > 0.01:
                    m.uyarilar.append(f"'{a['ad']}' ile '{b['ad']}' iç içe geçiyor ({v:.1f} mm³).")
    butun = Part.makeCompound([p["nesne"].Shape for p in m.parcalar])
    kutu = butun.BoundBox
    if not m.gorunus_l:
        m.gorunusler("on", "ust", "sol", "izo")
    _yaz("Görünüşler çıkarılıyor...")
    gorunusler = [Gorunus(m, t, kutu) for t in m.gorunus_l]
    olculeri_dogrula(m, gorunusler)
    genel_olculer(m, gorunusler, kutu)
    _yaz("Teknik resim yerleştiriliyor...")
    c, sablon, yer = yerlestir(m, gorunusler, bilgi)
    kok = _os.path.join(klasor, _os.environ.get("EVREN_CIZIM_AD") or ad)
    with open(kok + ".svg", "w", encoding="utf-8") as d:
        d.write(svg_yaz(c, yer["g"], yer["y"]))
    td = 0
    try:
        td = techdraw_sayfasi(m, gorunusler, sablon, yer, klasor)
    except Exception as e:  # sayfa isteğe bağlı: asıl resim SVG/PDF/DXF'tir
        m.uyarilar.append(f"FreeCAD içindeki TeknikResim sayfası kurulamadı: {e}")
    _yaz("STEP ve FCStd yazılıyor...")
    doc.recompute()
    nesneler = [p["nesne"] for p in m.parcalar]
    adlar = [n.Label for n in nesneler]
    for n, p in zip(nesneler, m.parcalar):
        n.Label = p["ad"]
    try:
        import Import
        Import.export(nesneler, kok + ".step")
    except Exception:
        Part.export(nesneler, kok + ".step")
    geri = Part.read(kok + ".step")
    m.kontrol("STEP dosyası geri okununca hacim (mm³)", geri.Volume, butun.Volume, max(0.01, butun.Volume * 1e-5))
    m.kontrol("STEP içindeki katı sayısı", len(geri.Solids), len(butun.Solids))
    doc.saveAs(kok + ".FCStd")
    if not App.GuiUp:
        _gorunurluk(doc, kok + ".FCStd", {n.Name for n in nesneler})
    ag = []
    hassas = max(0.02, kutu.DiagonalLength / 1500)
    for p in m.parcalar:
        n, u = p["nesne"].Shape.tessellate(hassas)
        ag.append({"n": [[round(k, 4) for k in q] for q in n], "u": [list(q) for q in u], "renk": list(p["renk"])})
    kullanilmayan = [a for a in m.par if a not in m.kullanilan and not any(a in m._adlar(q["formul"]) for q in m.par.values() if q["formul"])]
    if kullanilmayan:
        m.uyarilar.append("Modelde kullanılmayan parametreler: " + ", ".join(kullanilmayan))
    olculu = set().union(*[m._adlar(o["deger"]) for o in m.olculer if o["deger"] is not None and not isinstance(o["deger"], (int, float))] or [set()])
    gorunmeyen = [a for a, p in m.par.items() if p["birim"] == "mm" and a not in olculu and a not in kullanilmayan and not p["formul"]
                  and not any(abs(o["olculen"] - p["deger"]) < 0.005 for o in m.olculer)]
    if gorunmeyen:
        m.uyarilar.append("Resimde ölçüsü gösterilmeyen parametreler: " + ", ".join(gorunmeyen))
    if m.sabitler:
        m.uyarilar.append("Parametre yapılmamış sabit sayılar (kaynağı belirsiz ölçü): " + "; ".join(sorted(m.sabitler)[:12]))
    return {"ad": ad, "bilgi": bilgi, "parametreler": m.par, "eksikler": m.eksikler, "notlar": m.notlar, "parcalar": parcalar,
            "genel_boyut_mm": [kutu.XLength, kutu.YLength, kutu.ZLength], "kontroller": m.kontroller, "uyarilar": m.uyarilar,
            "sayfa": yer, "techdraw_olcu": td, "olcu_sayisi": len(m.olculer), "freecad": ".".join(App.Version()[:3]),
            "ogeler": c.o, "dogrusal": [{"kimlik": o["kimlik"], "g": o["g"], "cizgi": o["cizgi"], "yon": o["yon"], "on_ek": o["on_ek"],
                                          "varsayim": o["varsayim"], "olculen": o["olculen"]} for o in m.olculer if "cizgi" in o],
            "ag": ag}


def _gorunurluk(doc, yol, gorunen):
    """Komut satırında kaydedilen dosya ekranda boş açılır; bitmiş parçaları görünür yapan kaydı ekler."""
    import zipfile
    l = [n.Name for n in doc.Objects if n.TypeId.startswith(("Part::", "Sketcher::"))]
    vp = "".join(f'<ViewProvider name="{n}" expanded="0"><Properties Count="1" TransientCount="0"><Property name="Visibility" type="App::PropertyBool">'
                 f'<Bool value="{"true" if n in gorunen else "false"}"/></Property></Properties></ViewProvider>' for n in l)
    with zipfile.ZipFile(yol, "a", zipfile.ZIP_DEFLATED) as z:
        z.writestr("GuiDocument.xml", f'<?xml version="1.0" encoding="utf-8"?>\n<Document SchemaVersion="1"><ViewProviderData Count="{len(l)}">{vp}</ViewProviderData><Camera settings=""/></Document>')


def _calistir():
    klasor = _os.environ.get("EVREN_CIZIM_CIKTI") or _os.path.dirname(_os.path.abspath(globals().get("__file__") or "x"))
    ortam = globals()
    try:
        sonuc = {"ok": True, **_uret(klasor, dict(ortam.get("BILGI") or {}), ortam["PARAMETRELER"], list(ortam.get("EKSIKLER") or []), ortam["modelle"])}
    except Exception as e:
        iz = [f"satır {f.lineno}: {f.line}" for f in _tb.extract_tb(e.__traceback__) if f.name not in ("_calistir", "_uret")]
        sonuc = {"ok": False, "hata": str(e) if isinstance(e, CizimHatasi) else f"{type(e).__name__}: {e}", "iz": iz[:3]}
    with open(_os.path.join(klasor, "_sonuc.json"), "w", encoding="utf-8") as d:
        _json.dump(sonuc, d, ensure_ascii=False)
    if not sonuc["ok"]:
        _yaz("HATA: " + sonuc["hata"] + "\n" + "\n".join(sonuc["iz"]))
        return
    hatali = [k for k in sonuc["kontroller"] if k["durum"] == "hata"]
    _yaz(f"Bitti. {len(sonuc['kontroller']) - len(hatali)}/{len(sonuc['kontroller'])} denetim tamam. Klasör: {klasor}")
    for k in hatali:
        _yaz("  HATALI:", k["ad"], k.get("olculen"), "beklenen", k.get("beklenen"), k.get("not", ""))
    for u in sonuc["uyarilar"]:
        _yaz("  Uyarı:", u)


_calistir()
