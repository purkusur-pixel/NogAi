"""Matematik metnini SymPy ifadesine çevirir. eval kullanmaz; yalnızca aşağıdaki işlev ve sabitleri tanır.

Kabul edilenler: x^2 veya x**2, 2x, 3sin(x), sin x, sin^2(x), √x, |x|, n!, 0.5, 0,5 (ayraç dışında), y'(x), y'',
≤ ≥ ≠, zincir eşitsizlik (1 < x <= 3), [1, 2, 3] listeleri.
"""
from __future__ import annotations

import re

import sympy as sp

X = sp.Symbol("x")
ESDEGER = {"−": "-", "–": "-", "·": "*", "×": "*", "÷": "/", "≤": "<=", "≥": ">=", "≠": "!=", "∞": " oo ", "π": " pi ", "√": " sqrt ", "²": "^2", "³": "^3",
           "⁴": "^4", "θ": " theta ", "α": " alpha ", "β": " beta ", "λ": " lam ", "μ": " mu ", "σ": " sigma ", "ω": " omega ", "φ": " phi ", "{": "(", "}": ")", "’": "'", "′": "'", "″": "''"}
SABIT = {"pi": sp.pi, "e": sp.E, "E": sp.E, "i": sp.I, "I": sp.I, "oo": sp.oo, "inf": sp.oo, "sonsuz": sp.oo, "infinity": sp.oo}


def _log(x, taban=None):
    return sp.log(x) / sp.log(10 if taban is None else taban)


def _fakt(n):
    if n.is_number and n.is_real and n > 3000:
        raise ValueError("Faktöriyel için sayı çok büyük (en çok 3000).")
    return sp.factorial(n)


def _parcali(*a):
    """parcali(ifade1, koşul1, ifade2, koşul2, ..., diğer)"""
    c = [(a[i], a[i + 1]) for i in range(0, len(a) - 1, 2)]
    if len(a) % 2:
        c.append((a[-1], True))
    return sp.Piecewise(*c)


ISLEV = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "cot": sp.cot, "sec": sp.sec, "csc": sp.csc, "cosec": sp.csc, "tg": sp.tan, "ctg": sp.cot,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan, "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan, "acot": sp.acot, "atan2": sp.atan2,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh, "asinh": sp.asinh, "acosh": sp.acosh, "atanh": sp.atanh, "coth": sp.coth,
    "exp": sp.exp, "ln": sp.log, "log": _log, "log10": _log, "log2": lambda x: _log(x, 2),
    "sqrt": sp.sqrt, "karekok": sp.sqrt, "cbrt": lambda x: x ** sp.Rational(1, 3), "kupkok": lambda x: x ** sp.Rational(1, 3), "kok": lambda x, n: x ** (1 / n), "root": lambda x, n: x ** (1 / n),
    "abs": sp.Abs, "mutlak": sp.Abs, "sign": sp.sign, "isaret": sp.sign, "floor": sp.floor, "taban": sp.floor, "ceil": sp.ceiling, "tavan": sp.ceiling,
    "factorial": _fakt, "faktoriyel": _fakt, "binom": sp.binomial, "binomial": sp.binomial, "kombinasyon": sp.binomial, "permutasyon": lambda n, k: _fakt(n) / _fakt(n - k),
    "gamma": sp.gamma, "beta": sp.beta, "erf": sp.erf, "erfc": sp.erfc, "zeta": sp.zeta, "besselj": sp.besselj, "bessely": sp.bessely, "heaviside": sp.Heaviside, "dirac": sp.DiracDelta,
    "min": sp.Min, "max": sp.Max, "mod": sp.Mod, "ebob": sp.gcd, "gcd": sp.gcd, "ekok": sp.lcm, "lcm": sp.lcm,
    "re": sp.re, "im": sp.im, "conj": sp.conjugate, "eslenik": sp.conjugate, "arg": sp.arg, "parcali": _parcali, "piecewise": _parcali,
}
PARCA = re.compile(r"\s*(?:(\d+(?:\.\d+)?(?:[eE][+-]?\d+(?![\w.]))?|\.\d+)|([^\W\d_]\w*)|(\*\*|<=|>=|!=|==|[-+*/^=<>()\[\],;|!']))")
IFADE_SINIRI = 2000


class Ayristirici:
    def __init__(self, metin: str, islevler: dict | None = None):
        if len(metin) > IFADE_SINIRI:
            raise ValueError(f"İfade çok uzun (en çok {IFADE_SINIRI} karakter).")
        self.metin, self.islevler, self.notlar = metin, islevler or {}, []
        t = metin
        for a, b in ESDEGER.items():
            t = t.replace(a, b)
        self.p, i = [], 0
        t = t.rstrip()
        while i < len(t):
            m = PARCA.match(t, i)
            if not m:
                raise ValueError(f"'{metin}' içinde anlaşılmayan karakter: '{t[i:].strip()[:1]}'")
            tur = "sayi" if m[1] else "ad" if m[2] else "im"
            self.p.append((tur, m[1] or m[2] or ("^" if m[3] == "**" else m[3])))
            i = m.end()
        self._ondalik_virgul()
        self.i, self.derinlik, self.mutlak = 0, 0, 0

    def _ondalik_virgul(self):
        """Ayraç dışında 0,5 gibi yazım ondalıktır; ayraç içinde virgül her zaman ayırıcıdır."""
        out, d, j = [], 0, 0
        while j < len(self.p):
            t = self.p[j]
            d += t[1] in ("(", "[") and t[0] == "im"
            d -= t[1] in (")", "]") and t[0] == "im"
            if d == 0 and t[0] == "sayi" and "." not in t[1] and j + 2 < len(self.p) and self.p[j + 1] == ("im", ",") and self.p[j + 2][0] == "sayi" and "." not in self.p[j + 2][1]:
                out.append(("sayi", f"{t[1]}.{self.p[j + 2][1]}"))
                self.notlar.append(f"{t[1]},{self.p[j + 2][1]} ondalık sayı olarak okundu")
                j += 3
                continue
            out.append(t)
            j += 1
        self.p = out

    # -- yardımcılar
    def bak(self, k=0):
        return self.p[self.i + k] if self.i + k < len(self.p) else ("son", "")

    def al(self, *im):
        t = self.bak()
        if t[0] == "im" and t[1] in im:
            self.i += 1
            return t[1]
        return None

    def iste(self, im):
        if not self.al(im):
            raise ValueError(f"'{self.metin}' içinde '{im}' bekleniyordu, '{self.bak()[1] or 'ifade sonu'}' geldi.")

    # -- dilbilgisi
    def hepsi(self):
        e = self.iliski()
        if self.bak()[0] != "son":
            raise ValueError(f"'{self.metin}' içinde beklenmeyen '{self.bak()[1]}'")
        return e

    def iliski(self):
        l, op = [self.toplam()], []
        while (o := self.al("=", "==", "<=", ">=", "<", ">", "!=")):
            op.append(o)
            l.append(self.toplam())
        if not op:
            return l[0]
        S = {"=": lambda a, b: sp.Eq(a, b, evaluate=False), "==": lambda a, b: sp.Eq(a, b, evaluate=False), "!=": sp.Ne, "<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}
        k = [S[o](l[i], l[i + 1]) for i, o in enumerate(op)]
        return k[0] if len(k) == 1 else sp.And(*k)

    def toplam(self):
        e = self.carpim()
        while (o := self.al("+", "-")):
            b = self.carpim()
            e = e + b if o == "+" else e - b
        return e

    def ortuk(self):
        """Sıradaki parça çarpma işareti olmadan çarpan başlatabilir mi?"""
        t = self.bak()
        return t[0] in ("sayi", "ad") or t == ("im", "(") or (t == ("im", "|") and not self.mutlak)

    def carpim(self):
        e = self.isaret()
        while True:
            if (o := self.al("*", "/")):
                b = self.isaret()
                if o == "/" and b == 0:
                    raise ValueError(f"'{self.metin}' içinde sıfıra bölme var.")
                e = e * b if o == "*" else e / b
            elif self.ortuk():
                e = e * self.us()
            else:
                return e

    def isaret(self):
        if self.al("-"):
            return -self.isaret()
        if self.al("+"):
            return self.isaret()
        return self.us()

    def us(self):
        t = self.son_ek(self.temel())
        if self.al("^"):
            u = self.isaret()
            if t.is_number and u.is_number and t not in (0, 1, -1) and u.is_real and abs(u) > 20000:
                raise ValueError("Üs çok büyük (en çok 20000).")
            return t ** u
        return t

    def son_ek(self, e):
        while self.al("!"):
            e = _fakt(sp.sympify(e))
        return e

    def argumanlar(self, kapat=")"):
        l = []
        if self.al(kapat):
            return l
        eski, self.mutlak = self.mutlak, 0
        while True:
            l.append(self.iliski())
            if self.al(kapat):
                self.mutlak = eski
                return l
            if not self.al(",", ";"):
                raise ValueError(f"'{self.metin}' içinde ayraç kapanmamış veya virgül eksik ('{self.bak()[1] or 'ifade sonu'}').")

    def temel(self):
        tur, d = self.bak()
        self.i += 1
        self.derinlik += 1
        if self.derinlik > 4000:
            raise ValueError("İfade çok karmaşık.")
        if tur == "sayi":
            return sp.Rational(d) if abs(int(re.split("[eE]", d)[1]) if re.search("[eE]", d) else 0) <= 400 else self._hata("Sayı çok büyük.")
        if tur == "ad":
            return self.ad(d)
        if d == "(":
            l = self.argumanlar()
            return l[0] if len(l) == 1 else sp.Tuple(*l) if l else self._hata("Boş ayraç var.")
        if d == "[":
            return sp.Tuple(*self.argumanlar("]"))
        if d == "|":
            self.mutlak += 1
            e = self.toplam()
            self.mutlak -= 1
            self.iste("|")
            return sp.Abs(e)
        self._hata(f"'{self.metin}' içinde '{d or 'ifade sonu'}' beklenmiyordu.")

    def _hata(self, m):
        raise ValueError(m)

    def ad(self, d):
        if d in self.islevler:                       # diferansiyel denklemdeki bilinmeyen fonksiyon
            f, x = self.islevler[d]
            n = 0
            while self.al("'"):
                n += 1
            deger = x
            if self.bak() == ("im", "("):
                yedek = self.i
                self.i += 1
                a = self.argumanlar()
                if len(a) == 1:
                    deger = a[0]
                else:
                    self.i = yedek
            e = sp.diff(f(x), x, n) if n else f(x)
            return e if deger == x else sp.Subs(e, x, deger) if n else f(deger)
        k = d if d in ISLEV else d.lower() if d.lower() in ISLEV and len(d) > 1 else None
        if k == "beta" and self.bak() != ("im", "("):
            k = None
        if k:
            us = None
            if self.bak() == ("im", "^"):            # sin^2(x)
                self.i += 1
                us = self.isaret() if self.bak() == ("im", "-") else self.temel()
                if us == -1:
                    raise ValueError(f"{d}^-1 belirsiz; ters fonksiyon için arc{d}, çarpmaya göre ters için 1/{d}(x) yazın.")
            if self.al("("):
                a = self.argumanlar()
            else:                                    # sin 2x
                a = [self.us()]
                while self.ortuk() and not (self.bak()[0] == "ad" and self.bak()[1] in ISLEV):
                    a[0] = a[0] * self.us()
            if k == "log" and len(a) == 1:
                self.notlar.append("log 10 tabanında okundu (doğal logaritma: ln)")
            try:
                e = ISLEV[k](*a)
            except TypeError:
                raise ValueError(f"{d} işlevine {len(a)} değer verildi, bu sayı uygun değil. Ondalık ayırıcı olarak nokta kullanın.") from None
            e = sp.sympify(e)
            return e ** us if us is not None else e
        if d in SABIT:
            if d == "e" or d == "i":
                self.notlar.append({"e": "e = 2,718… sabiti olarak okundu", "i": "i sanal birim olarak okundu"}[d])
            return SABIT[d]
        if len(d) in (2, 3) and set(d) <= set("xyzt"):   # xy -> x*y
            self.notlar.append(f"{d} = {'·'.join(d)} olarak okundu")
            return sp.Mul(*[sp.Symbol(c) for c in d])
        if self.bak() == ("im", "(") and len(d) > 2:
            raise ValueError(f"'{d}' adlı işlev bilinmiyor.")
        return sp.Symbol("lamda" if d == "lam" else d)


def oku(metin, islevler=None, notlar: list | None = None):
    """Metni ifadeye çevirir. notlar listesi verilirse yorum farkları oraya yazılır."""
    if isinstance(metin, (int, float)) and not isinstance(metin, bool):
        metin = repr(metin)
    a = Ayristirici(str(metin), islevler)
    e = a.hepsi()
    if notlar is not None:
        notlar += [n for n in a.notlar if n not in notlar]
    return e
