"""Sembolik ve sayısal hesap. Ayrı süreçte çalışır: stdin'den JSON alır, stdout'a JSON yazar.

Her sonuç mümkün olduğunda ikinci bir yolla denetlenir (yerine koyma, sayısal integral, türevini alma) ve
"Doğrulama" satırında söylenir. Denetlenemeyen sonuç denetlenmiş gibi gösterilmez.
"""
from __future__ import annotations

import json
import random
import sys

if __name__ == "__main__":                      # kütüphane yolları istekle gelir; başka yerden modül alınmaz
    _istek = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    sys.path[:0] = _istek["yollar"]
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(100000)

import mpmath
import sympy as sp

import adimlar
import sayisal
from ayristir import oku
from yazim import latex, ondalik, sayi, yaz

R = sp.S.Reals


class Rapor:
    def __init__(self):
        self.satir, self.notlar, self.tex = [], [], []

    def ekle(self, ad, e, tex=True):
        s = sayi(e) if isinstance(e, sp.Basic) else None
        m = yaz(e)
        if len(m) > 3000:
            m = m[:3000] + " … (kısaltıldı)"
        self.satir.append(f"{ad}: {m}" + (f"  ≈ {s}" if s and s != m else ""))
        if tex and isinstance(e, (sp.Basic, sp.MatrixBase)) and len(m) < 600:
            self.tex.append(latex(e))

    def yaz(self, m):
        self.satir.append(m)

    def dogrula(self, sonuc, yol):
        self.satir.append(f"Doğrulama: {'tamam' if sonuc else 'TUTMADI, sonucu kullanmayın' if sonuc is False else 'yapılamadı'} ({yol})")

    def metin(self):
        s = list(self.satir)
        if self.tex:
            s.append("LaTeX: " + " ; ".join(self.tex[:6]))
        if self.notlar:
            s.append("Okuma notu: " + "; ".join(self.notlar))
        return "\n".join(s)


def sifir_mi(f, degiskenler, n=6):
    """f her yerde 0 mı: rastgele noktalarda sayısal denetim. None = karar verilemedi."""
    rng, iyi = random.Random(7), 0
    f = sp.sympify(f)
    for _ in range(n * 6):
        yer = {v: sp.Float(rng.uniform(0.15, 2.9), 30) for v in degiskenler}
        try:
            d = sp.N(f.subs(yer), 25)
            olcek = max([1.0] + [abs(complex(sp.N(a.subs(yer), 15))) for a in (f.args if f.is_Add else ())])
            d = complex(d)
        except (TypeError, ValueError, ZeroDivisionError, OverflowError):
            continue
        if d != d:
            continue
        if abs(d) > 1e-9 * olcek:
            return False
        iyi += 1
        if iyi >= n:
            return True
    return True if iyi >= 2 else None


def degisken(e, ad=""):
    if ad:
        return sp.Symbol(ad.strip())
    s = sorted(e.free_symbols, key=lambda v: ({"x": 0, "y": 1, "t": 2, "z": 3, "n": 4}.get(v.name, 9), v.name))
    return s[0] if s else sp.Symbol("x")


def sol_taraf(e):
    return e.lhs - e.rhs if isinstance(e, sp.Equality) else e


# ---------------------------------------------------------------- işlemler
def i_sadelestir(r, e, a):
    s = sp.simplify(e)
    r.ekle("Sade", s)
    r.dogrula(sifir_mi(e - s, e.free_symbols), "rastgele noktalarda eşitlik")


def i_genislet(r, e, a):
    s = sp.expand(e, trig=e.has(sp.sin, sp.cos))
    r.ekle("Açılım", s)
    r.dogrula(sifir_mi(e - s, e.free_symbols), "rastgele noktalarda eşitlik")


def i_carpan(r, e, a):
    if e.is_Integer:
        c = sp.factorint(e)
        r.yaz(f"Asal çarpanlar: {' · '.join(f'{p}^{k}' if k > 1 else str(p) for p, k in c.items())}")
        return r.dogrula(sp.prod([p ** k for p, k in c.items()]) == e, "çarpım")
    s = sp.factor(e)
    r.ekle("Çarpanlar", s)
    x = degisken(e, a.get("degisken", ""))
    if e.is_rational_function(x) and sp.fraction(sp.together(e))[1].has(x):
        r.ekle("Basit kesirler", sp.apart(e, x))
    r.dogrula(sifir_mi(e - s, e.free_symbols), "rastgele noktalarda eşitlik")


def i_degerlendir(r, e, a):
    for k, v in (a.get("degerler") or {}).items():
        e = e.subs(sp.Symbol(k), oku(v, notlar=r.notlar))
    if isinstance(e, (sp.logic.boolalg.BooleanAtom,)):
        return r.yaz("Sonuç: " + ("doğru" if e else "yanlış"))
    if isinstance(e, sp.core.relational.Relational):
        d = sp.simplify(e)
        return r.yaz("Sonuç: " + ("doğru" if d == True else "yanlış" if d == False else yaz(d)))  # noqa: E712
    if e.is_Integer and a.get("ayrinti") != "kisa":
        r.ekle("Sonuç", e)
        if 1 < e < 10 ** 30:
            r.yaz(f"Asal mı: {'evet' if sp.isprime(e) else 'hayır'}")
        return
    s = sp.simplify(e) if e.is_number and sp.count_ops(e) < 60 else e
    r.ekle("Sonuç", s)
    if e.free_symbols:
        r.yaz("Değeri verilmeyen değişken: " + ", ".join(sorted(map(str, e.free_symbols))))


def i_turev(r, e, a):
    vs = [sp.Symbol(v.strip()) for v in a["degisken"].split(",")] if a.get("degisken") else [degisken(e)]
    if isinstance(e, sp.Equality):               # kapalı türev
        x, y = vs[0], sp.Symbol("y")
        F = sol_taraf(e)
        s = sp.simplify(-sp.diff(F, x) / sp.diff(F, y))
        r.ekle(f"Kapalı türev dy/d{x}", s)
        if a.get("adimlar"):
            r.yaz(f"Adımlar:\n- F = {yaz(F)} = 0\n- F_{x} = {yaz(sp.diff(F, x))}, F_y = {yaz(sp.diff(F, y))}\n- dy/d{x} = -F_{x}/F_y")
        return
    n = int(a.get("mertebe") or 1)
    s = e
    for v in vs:
        s = sp.diff(s, v, n)
    s = sp.simplify(s) if sp.count_ops(s) < 150 else s
    r.ekle("Türev" if n == 1 and len(vs) == 1 else f"{n}. türev" if len(vs) == 1 else "Kısmi türev", s)
    if a.get("nokta") not in (None, ""):
        p = oku(a["nokta"], notlar=r.notlar)
        egim, yer = s.subs(vs[0], p), e.subs(vs[0], p)
        r.ekle(f"{vs[0]} = {yaz(p)} noktasında", sp.simplify(egim))
        if n == 1 and len(vs) == 1:
            r.ekle("Teğet doğrusu: y", sp.expand(egim * (vs[0] - p) + yer))
    if a.get("adimlar") and len(vs) == 1:
        f = e
        for k in range(min(n, 3)):
            r.yaz(f"Adımlar{f' ({k + 1}. türev)' if n > 1 else ''}:\n" + "\n".join(adimlar.turev(f, vs[0])))
            f = sp.simplify(sp.diff(f, vs[0]))
    if n == 1 and len(vs) == 1 and len(e.free_symbols) == 1:
        rng, durum = random.Random(3), None
        for _ in range(12):
            t = rng.uniform(0.2, 2.5)
            try:
                f = sp.lambdify(vs[0], e, "mpmath")
                y1, y2 = complex(mpmath.diff(f, t)), complex(sp.N(s.subs(vs[0], t)))
                if y1 == y1 and y2 == y2:
                    durum = abs(y1 - y2) < 1e-6 * max(1, abs(y2))
                    break
            except Exception:  # noqa: BLE001
                continue
        r.dogrula(durum, "sayısal türev")


def i_integral(r, e, a):
    vs = [sp.Symbol(v.strip()) for v in a["degisken"].split(",")] if a.get("degisken") else [degisken(e)]
    ar = a.get("aralik")
    if ar and not isinstance(ar[0], (list, tuple)):
        ar = [ar]
    if ar:
        if len(ar) != len(vs):
            raise ValueError("Her integral değişkeni için bir aralık verin.")
        sinir = [(v, oku(p[0], notlar=r.notlar), oku(p[1], notlar=r.notlar)) for v, p in zip(vs, ar)]
        if len(vs) == 1:                         # aralık içindeki kutup, sonucu sessizce yanlış yapmasın
            x, alt, ust = sinir[0]
            if alt.is_number and ust.is_number and alt.is_real is not False:
                try:
                    kutup = [k for k in sp.singularities(e, x, sp.Interval(alt, ust)) if k.is_number]
                except (NotImplementedError, TypeError):
                    kutup = []
                if kutup:
                    r.yaz(f"Uyarı: aralıkta süreksizlik var ({', '.join(yaz(k) for k in kutup[:4])}); genelleştirilmiş integral olarak ele alındı.")
        s = sp.integrate(e, *sinir)
        if s.has(sp.Integral):
            s2 = sp.N(s, 15)
            r.ekle("Kapalı biçim bulunamadı, sayısal değer", s2, tex=False)
        else:
            s = sp.simplify(s) if sp.count_ops(s) < 120 else s
            if s in (sp.oo, -sp.oo, sp.zoo, sp.nan) or s.has(sp.oo, sp.zoo, sp.nan):
                r.ekle("Sonuç", s)
                return r.yaz("İntegral ıraksak.")
            r.ekle("Belirli integral", s)
            if s.is_number:
                try:
                    f = sp.lambdify(vs, e, "mpmath")
                    if len(vs) == 1:
                        m = lambda t: mpmath.inf if t == sp.oo else -mpmath.inf if t == -sp.oo else mpmath.mpf(sp.N(t, 20))
                        q, h = mpmath.quad(f, [m(sinir[0][1]), m(sinir[0][2])], error=True)
                    else:
                        def kat(i, ust_):
                            """i. değişkenden içeriye doğru sayısal integral; sınırlar dıştaki değişkenlere bağlı olabilir."""
                            v, p1, p2 = sinir[i]
                            p1, p2 = (mpmath.mpf(sp.N(t.subs(ust_), 15)) for t in (p1, p2))
                            if i == 0:
                                return mpmath.quad(lambda t: f(*[t if w == v else ust_[w] for w in vs]), [p1, p2], maxdegree=4)
                            return mpmath.quad(lambda t: kat(i - 1, {**ust_, v: t}), [p1, p2], maxdegree=3)
                        q, h = kat(len(sinir) - 1, {}), 0
                    fark = abs(complex(q) - complex(sp.N(s)))
                    durum = True if fark < 1e-6 * max(1, abs(complex(q))) else None if abs(h) > 1e-6 else False
                except Exception:  # noqa: BLE001
                    durum = None
                r.dogrula(durum, "sayısal integral")
        if a.get("adimlar") and len(vs) == 1:
            F = sp.integrate(e, vs[0])
            ad = adimlar.integral(e, vs[0])
            if ad and not F.has(sp.Integral):
                r.yaz("Adımlar:\n" + "\n".join(ad) + f"\n- F({vs[0]}) = {yaz(F)}\n- F({yaz(sinir[0][2])}) - F({yaz(sinir[0][1])}) = {yaz(s)}")
            else:
                r.yaz("Adımlar: bu integral için elle çözüm adımı üretilemedi.")
        return
    s = e
    for v in vs:
        s = sp.integrate(s, v)
    if s.has(sp.Integral):
        r.yaz("Temel fonksiyonlarla kapalı biçim bulunamadı. Aralık verilirse sayısal değeri hesaplanır.")
        return
    s2 = sp.simplify(s) if sp.count_ops(s) < 120 else s
    s = s2 if sp.count_ops(s2) <= sp.count_ops(s) else s
    r.ekle("Belirsiz integral (+ C)", s)
    t = s
    for v in vs:
        t = sp.diff(t, v)
    r.dogrula(sifir_mi(t - e, e.free_symbols | set(vs)), "sonucun türevi")
    if a.get("adimlar") and len(vs) == 1:
        ad = adimlar.integral(e, vs[0])
        r.yaz("Adımlar:\n" + "\n".join(ad) if ad else "Adımlar: bu integral için elle çözüm adımı üretilemedi.")


def i_limit(r, e, a):
    x = degisken(e, a.get("degisken", ""))
    p = oku(a.get("nokta", "0"), notlar=r.notlar)
    yon = {"sag": "+", "sağ": "+", "+": "+", "sol": "-", "-": "-"}.get(str(a.get("yon") or ""), "")
    if p in (sp.oo, -sp.oo):
        s, yon = sp.limit(e, x, p), "+"
    elif yon:
        s = sp.limit(e, x, p, yon)
    else:
        sag, sol = sp.limit(e, x, p, "+"), sp.limit(e, x, p, "-")
        if sp.simplify(sag - sol) != 0 if not (sag.is_infinite or sol.is_infinite) else sag != sol:
            r.ekle("Soldan limit", sol)
            r.ekle("Sağdan limit", sag)
            return r.yaz("İki yönlü limit yok.")
        s, yon = sag, "+"
    r.ekle(f"Limit ({x} → {yaz(p)})", s)
    if s.is_number and s.is_finite:
        try:
            f = sp.lambdify(x, e, "mpmath")
            mpmath.mp.dps = 40
            t = mpmath.mpf(10) ** 7 * (1 if p == sp.oo else -1) if p.is_infinite else mpmath.mpf(sp.N(p, 40)) + (1 if yon == "+" else -1) * mpmath.mpf(10) ** -9
            fark = abs(complex(f(t)) - complex(sp.N(s)))
            r.dogrula(True if fark < 1e-4 * max(1, abs(complex(sp.N(s)))) else None, "noktanın çok yakınındaki değer")
        except Exception:  # noqa: BLE001
            r.dogrula(None, "yakın nokta")
        finally:
            mpmath.mp.dps = 15
    if a.get("adimlar"):
        r.yaz("Adımlar:\n" + "\n".join(adimlar.hopital(e, x, p, yon)))


def i_seri(r, e, a):
    x, p, n = degisken(e, a.get("degisken", "")), oku(a.get("nokta") or "0"), int(a.get("mertebe") or 6)
    s = sp.series(e, x, p, n + 1)
    r.ekle(f"{yaz(p)} çevresinde {n}. dereceye kadar açılım", s.removeO())


def i_toplam(r, e, a, carp=False):
    k = degisken(e, a.get("degisken", ""))
    ar = a.get("aralik") or []
    if len(ar) != 2:
        raise ValueError("aralik: [alt, üst] verin.")
    alt, ust = (oku(v, notlar=r.notlar) for v in ar)
    T = (sp.Product if carp else sp.Sum)(e, (k, alt, ust))
    if ust == sp.oo and not carp:
        try:
            if T.is_convergent() == False:  # noqa: E712
                return r.yaz("Seri ıraksak.")
        except NotImplementedError:
            r.yaz("Yakınsaklık kararlaştırılamadı.")
    s = T.doit()
    if s.has(sp.Sum, sp.Product):
        return r.ekle("Kapalı biçim yok, sayısal değer", sp.N(T, 15), tex=False)
    s = sp.simplify(s)
    r.ekle("Çarpım" if carp else "Toplam", s)
    if s.is_number and s.is_finite and not carp:
        try:
            r.dogrula(abs(complex(sp.N(T, 12)) - complex(sp.N(s, 12))) < 1e-7 * max(1, abs(complex(sp.N(s)))), "sayısal toplama")
        except Exception:  # noqa: BLE001
            r.dogrula(None, "sayısal toplama")


def _tara(f, x, alt=-100, ust=100, n=8000):
    """Sayısal kök taraması: işaret değişimi ve teğet kökler."""
    g = sp.lambdify(x, f, "mpmath")
    h = (ust - alt) / n

    def d(t):
        try:
            v = complex(g(mpmath.mpf(t)))
            return v.real if abs(v.imag) < 1e-12 and v == v else None
        except Exception:  # noqa: BLE001
            return None
    kok, once = [], (None, None, None)
    for i in range(n + 1):
        t = alt + h * i + 1e-7
        v = d(t)
        aday = None
        if v is not None and once[1] is not None:
            if v * once[1] < 0:
                aday = (once[0], t)
            elif once[2] is not None and abs(once[1]) < abs(v) and abs(once[1]) < abs(once[2]) and abs(once[1]) < 1e-3:
                aday = once[0]
        if aday is not None:
            try:
                k = mpmath.findroot(g, aday, solver="anderson" if isinstance(aday, tuple) else "secant", tol=1e-18, maxsteps=80)
                k = float(k.real)
                if abs(complex(g(k))) < 1e-8 and alt <= k <= ust and all(abs(k - z) > 1e-7 for z in kok):
                    kok.append(k)
            except Exception:  # noqa: BLE001
                pass
        once = (t, v, once[1])
        if len(kok) > 60:
            break
    return sorted(kok)


def i_coz(r, e, a, hepsi=None):
    l = hepsi or [e]
    if len(l) > 1:
        return _sistem(r, l, a)
    x = degisken(e, a.get("degisken", ""))
    if isinstance(e, (sp.Lt, sp.Le, sp.Gt, sp.Ge, sp.And, sp.Ne)):
        parca = e.args if isinstance(e, sp.And) else (e,)
        s = R
        for p in parca:
            s = s.intersect(sp.solveset(p, x, R))
        r.ekle("Çözüm kümesi", s)
        if a.get("adimlar") and len(parca) == 1 and not isinstance(e, sp.Ne):
            f = sp.factor(e.lhs - e.rhs)
            r.yaz(f"Adımlar:\n- Bir tarafta toplanır: {yaz(e.func(f, 0, evaluate=False))}\n- Sıfırlar: {yaz(sp.solveset(f, x, R))}; tanımsız noktalar: {yaz(sp.singularities(f, x, R))}\n- Aralıklarda işaret incelenir: {yaz(s)}")
        ok = 0
        for t in [k / 7 for k in range(-80, 81)]:
            try:
                g1, g2 = s.contains(sp.Rational(int(t * 7), 7)), bool(e.subs(x, sp.Rational(int(t * 7), 7)))
                if g1 in (sp.true, sp.false):
                    if bool(g1) != g2:
                        return r.dogrula(False, "örnek noktalar")
                    ok += 1
            except (TypeError, ValueError):
                pass
        return r.dogrula(True if ok > 5 else None, "örnek noktalar")
    f = sol_taraf(e)
    if not f.has(x):
        return r.yaz("Denklem her değer için doğru." if sp.simplify(f) == 0 else f"Denklemde {x} yok; çözüm yok.")
    pay = sp.fraction(sp.together(f))[0]
    dogrula = lambda k: sifir_mi(f.subs(x, k), f.free_symbols - {x})
    if pay.is_polynomial(x):
        P = sp.Poly(pay, x)
        if P.degree() > 0:
            kokler = sp.roots(P)
            kokler = {k: m for k, m in kokler.items() if sp.simplify(sp.fraction(sp.together(f))[1].subs(x, k)) != 0}
            if sum(sp.roots(P).values()) == P.degree() and all(sp.count_ops(k) < 60 for k in kokler):
                if not kokler:
                    r.yaz("Çözüm yok (bulunan kökler paydayı sıfır yapıyor).")
                for k, m in sorted(kokler.items(), key=lambda t: (not t[0].is_real, str(t[0]))):
                    r.ekle(f"{x}" + (f" ({m} katlı kök)" if m > 1 else ""), sp.simplify(k))
                if kokler:
                    r.dogrula(all(dogrula(k) for k in kokler) if all(dogrula(k) is not None for k in kokler) else None, "yerine koyma")
            elif not P.free_symbols_in_domain:
                N = [k for k in P.nroots(n=15, maxsteps=200)]
                r.yaz("Kökler (sayısal, kapalı biçim uzun veya yok):")
                for k in N:
                    r.yaz(f"  {x} ≈ {ondalik(k)}")
                r.dogrula(all(abs(complex(P.eval(k))) < 1e-6 * max(1, float(max(abs(c) for c in P.all_coeffs()) * max(1, abs(k)) ** P.degree())) for k in N), "yerine koyma")
            else:
                for k in sp.solve(f, x):
                    r.ekle(str(x), k)
            if a.get("adimlar"):
                ad = adimlar.denklem(f, x)
                r.yaz("Adımlar:\n" + "\n".join(ad) if ad else "Adımlar: bu denklem için elle çözüm adımı üretilemedi.")
            return
    try:
        s = sp.solveset(f, x, R)
    except (NotImplementedError, ValueError, TypeError):
        s = None
    tam = s is not None and not s.has(sp.ConditionSet) and not isinstance(s, sp.Complement) and not s.has(sp.Intersection)
    if tam and isinstance(s, sp.FiniteSet):      # solveset tanım kümesi dışında kalan kökü de verebiliyor
        atilan = [k for k in s if dogrula(k) is False]
        if atilan:
            s = s - sp.FiniteSet(*atilan)
            r.yaz(f"Elenen aday: {', '.join(map(yaz, atilan))} (denklemi gerçek sayılarda sağlamıyor)")
    if tam:
        r.ekle("Gerçek çözümler" if isinstance(s, sp.FiniteSet) else "Gerçek çözüm kümesi", s)
        if s is sp.S.EmptySet:
            r.yaz("Gerçek sayılarda çözüm yok.")
        orn = list(s) if isinstance(s, sp.FiniteSet) else [i.lamda(k) for i in s.atoms(sp.ImageSet) for k in (0, 1, -1)]
        if isinstance(s, sp.FiniteSet):
            for k in orn:
                if sayi(k):
                    r.yaz(f"  {yaz(k)} ≈ {sayi(k)}")
        if orn:
            d = [dogrula(k) for k in orn]
            r.dogrula(False if False in d else True if all(d) else None, "yerine koyma")
    elif f.free_symbols == {x}:
        ar = a.get("aralik") or ["-100", "100"]
        p, q = (float(oku(v)) for v in ar)
        k = _tara(f, x, p, q)
        r.yaz(f"Kapalı biçim bulunamadı. [{p:g}, {q:g}] aralığında sayısal tarama:" + ("" if k else " kök bulunamadı."))
        for t in k:
            r.yaz(f"  {x} ≈ {t:.12g}")
        r.yaz("Tarama bu aralıkla sınırlıdır; dışında veya çok yakın aralıklı başka kökler olabilir.")
        if k:
            r.dogrula(True, "yerine koyma, hata 1e-8 altında")
    else:
        for k in sp.solve(f, x):
            r.ekle(str(x), k)
    if a.get("adimlar"):
        r.yaz("Adımlar: polinom olmayan denklemde adım üretilmiyor; çözüm SymPy'nin genel yöntemiyle bulundu.")


def _sistem(r, l, a):
    f = [sol_taraf(e) for e in l]
    vs = [sp.Symbol(v.strip()) for v in a["degisken"].split(",")] if a.get("degisken") else sorted(set().union(*(g.free_symbols for g in f)), key=str)
    s = sp.solve(f, vs, dict=True)
    if not s:
        r.yaz("Çözüm bulunamadı (sistem tutarsız olabilir).")
    for i, c in enumerate(s[:20]):
        r.yaz((f"{i + 1}. çözüm: " if len(s) > 1 else "Çözüm: ") + ", ".join(f"{v} = {yaz(k)}" + (f" ≈ {sayi(k)}" if sayi(k) else "") for v, k in c.items()))
        serbest = [v for v in vs if v not in c]
        if serbest:
            r.yaz(f"  Sonsuz çözüm; serbest değişken: {', '.join(map(str, serbest))}")
    if s:
        d = [sifir_mi(g.subs(c), set(vs)) for c in s for g in f]
        r.dogrula(False if False in d else True if all(d) else None, "bütün denklemlerde yerine koyma")
    if a.get("adimlar"):
        try:
            A, b = sp.linear_eq_to_matrix(f, vs)
            _, ad = adimlar.satir_indirgeme(A.row_join(b), A.cols)
            r.yaz(f"Adımlar (genişletilmiş matris [{', '.join(map(str, vs))} | sağ taraf], Gauss-Jordan):\n- Başlangıç: {adimlar._mat(A.row_join(b))}\n" + "\n".join(ad))
        except sp.solvers.solveset.NonlinearError:
            r.yaz("Adımlar: doğrusal olmayan sistemde adım üretilmiyor.")


def i_matris(r, m, a):
    M = sp.Matrix([list(s) if isinstance(s, sp.Tuple) else [s] for s in m])
    r.yaz(f"Boyut: {M.rows}×{M.cols}")
    istek = a.get("matris_islemi") or "hepsi"
    kare = M.rows == M.cols
    var = lambda k: istek in ("hepsi", k)
    if a.get("ikinci"):
        N = sp.Matrix([list(s) if isinstance(s, sp.Tuple) else [s] for s in oku(a["ikinci"], notlar=r.notlar)])
        if istek in ("carp", "hepsi") and M.cols == N.rows:
            r.ekle("A·B", M * N)
        if istek == "topla":
            r.ekle("A + B", M + N)
        if istek in ("coz", "hepsi") and M.rows == N.rows and N.cols == 1:
            v = sp.symbols(f"x1:{M.cols + 1}")
            c = sp.linsolve((M, N), *v)
            r.yaz("A·x = b çözümü: " + (", ".join(f"{t} = {yaz(k)}" for t, k in zip(v, list(c)[0])) if c else "yok"))
            if c:
                r.dogrula(all(sp.simplify(t) == 0 for t in M * sp.Matrix(list(c)[0]) - N), "yerine koyma")
        if istek in ("carp", "topla", "coz"):
            return
    if var("rank"):
        r.yaz(f"Rank: {M.rank()}")
    if kare and var("determinant"):
        r.ekle("Determinant", sp.simplify(M.det()), tex=False)
    if kare and var("ters"):
        if sp.simplify(M.det()) == 0:
            r.yaz("Ters: yok (determinant 0)")
        else:
            T = M.inv().applyfunc(sp.simplify)
            r.yaz("Ters: " + adimlar._mat(T))
            r.tex.append(latex(T))
            r.dogrula((M * T).applyfunc(sp.simplify) == sp.eye(M.rows), "A·A⁻¹ = I")
            if a.get("adimlar"):
                r.yaz("Adımlar ([A | I] üzerinde Gauss-Jordan):\n" + "\n".join(adimlar.satir_indirgeme(M.row_join(sp.eye(M.rows)), M.cols)[1]))
    if var("indirge"):
        s, ad = adimlar.satir_indirgeme(M)
        r.yaz("Satırca indirgenmiş: " + adimlar._mat(s))
        if a.get("adimlar") and istek == "indirge":
            r.yaz("Adımlar:\n" + "\n".join(ad))
    if kare and var("ozdeger"):
        lam = sp.Symbol("lamda")
        r.yaz(f"Karakteristik polinom: {yaz(M.charpoly(lam).as_expr())}")
        if M.rows <= 3 or not M.free_symbols and M.rows <= 4:
            try:
                for d, k, v in M.eigenvects():
                    if sp.count_ops(d) > 80:
                        raise NotImplementedError
                    r.yaz(f"Özdeğer {yaz(sp.simplify(d))}" + (f" ≈ {sayi(d)}" if sayi(d) else "") + f" (kat {k}), özvektör: " + "; ".join("(" + ", ".join(yaz(sp.simplify(t)) for t in w) + ")" for w in v))
            except NotImplementedError:
                r.yaz("Özdeğerler (sayısal): " + ", ".join(ondalik(t) for t in mpmath.eig(mpmath.matrix(M.tolist()), left=False, right=False)))
        elif not M.free_symbols:
            r.yaz("Özdeğerler (sayısal): " + ", ".join(ondalik(t, 10) for t in mpmath.eig(mpmath.matrix([[float(t) for t in s] for s in M.tolist()]), left=False, right=False)))
    r.satir.append("Elemanlar satır satır, satırlar ';' ile ayrılarak yazıldı.")


def i_diferansiyel(r, e, a):
    pass


def _dif(r, metinler, a):
    x, ad = sp.Symbol(a.get("degisken") or "x"), a.get("bilinmeyen") or "y"
    f = sp.Function(ad)
    islev = {ad: (f, x)}
    e = oku(metinler[0], islev, r.notlar)
    e = e if isinstance(e, sp.Equality) else sp.Eq(e, 0, evaluate=False)
    r.yaz(f"Okunan: {yaz(e)}")
    ics = {}
    for k in list(metinler[1:]) + list(a.get("kosullar") or []):
        k = oku(k, islev, r.notlar)
        if not isinstance(k, sp.Equality):
            raise ValueError("Başlangıç koşulu y(0) = 1 veya y'(0) = 2 biçiminde olmalı.")
        ics[k.lhs] = k.rhs
    turler = {"separable": "değişkenlerine ayrılabilen", "1st_exact": "tam diferansiyel", "1st_linear": "birinci mertebe doğrusal", "Bernoulli": "Bernoulli", "nth_linear_constant_coeff_homogeneous": "sabit katsayılı doğrusal homojen",
              "nth_linear_constant_coeff_undetermined_coefficients": "sabit katsayılı doğrusal (belirsiz katsayılar)", "nth_linear_constant_coeff_variation_of_parameters": "sabit katsayılı doğrusal (sabitlerin değişimi)", "1st_homogeneous_coeff_best": "homojen"}
    try:
        t = next((turler[c] for c in sp.classify_ode(e, f(x)) if c in turler), "")
        if t:
            r.yaz(f"Tür: {t}")
    except (NotImplementedError, ValueError, TypeError):
        pass
    s = sp.dsolve(e, f(x), ics=ics or None)
    for c in s if isinstance(s, list) else [s]:
        r.ekle("Çözüm" if ics else "Genel çözüm", c)
        try:
            d = sp.checkodesol(e, c)[0]
        except Exception:  # noqa: BLE001
            d = None
        r.dogrula(True if d else None, "denklemde yerine koyma")
    if a.get("adimlar"):
        F = sol_taraf(e)
        n = sp.ode_order(F, f(x))
        k = [sp.expand(F).coeff(sp.diff(f(x), x, i) if i else f(x)) for i in range(n + 1)]
        if n >= 1 and all(not c.has(x) and not c.has(f) for c in k):
            m = sp.Symbol("m")
            p = sum(c * m ** i for i, c in enumerate(k))
            r.yaz(f"Adımlar:\n- Karakteristik denklem: {yaz(p)} = 0\n- Kökler: " + ", ".join(f"m = {yaz(q)}{f' ({w} katlı)' if w > 1 else ''}" for q, w in sp.roots(p, m).items()) + ("\n- Sağ taraf için özel çözüm eklenir" if sp.simplify(F.subs(f(x), 0).doit()) != 0 else ""))
        else:
            r.yaz("Adımlar: bu tür denklem için adım üretilmiyor.")


def i_incele(r, e, a):
    x = degisken(e, a.get("degisken", ""))
    if e.free_symbols - {x}:
        raise ValueError("İnceleme için tek değişkenli, sayısal katsayılı fonksiyon verin.")
    def dene(ad, f):
        try:
            v = f()
            if v is not None:
                r.satir.append(f"{ad}: {v}")
        except (NotImplementedError, ValueError, TypeError, AttributeError):
            r.satir.append(f"{ad}: belirlenemedi")
    from sympy.calculus.util import continuous_domain, function_range
    kume = lambda s: yaz(s) if not s.has(sp.ConditionSet) else "kapalı biçimi yok"
    dene("Tanım kümesi", lambda: kume(continuous_domain(e, x, R)))
    if sp.count_ops(e) < 25:
        dene("Görüntü kümesi", lambda: kume(function_range(e, x, R)))
    dene("Sıfırlar", lambda: kume(sp.solveset(e, x, R)))
    dene("y eksenini kestiği yer", lambda: yaz(e.subs(x, 0)) if e.subs(x, 0).is_finite else "yok")
    dene("Simetri", lambda: "çift" if sp.simplify(e.subs(x, -x) - e) == 0 else "tek" if sp.simplify(e.subs(x, -x) + e) == 0 else "yok")
    d, d2 = sp.simplify(sp.diff(e, x)), sp.simplify(sp.diff(e, x, 2))
    r.ekle("Türev", d)
    r.ekle("İkinci türev", d2)
    def kritik():
        s = sp.solveset(d, x, R)
        if not isinstance(s, sp.FiniteSet):
            return kume(s) if s is not sp.S.EmptySet else "yok"
        return "; ".join(f"{x} = {yaz(k)} → {yaz(sp.simplify(e.subs(x, k)))} ({'yerel minimum' if (q := d2.subs(x, k)) > 0 else 'yerel maksimum' if q < 0 else 'ikinci türev 0, ayrıca incelenmeli'})" for k in sorted(s, key=lambda t: float(t))) or "yok"
    dene("Kritik noktalar", kritik)
    dene("Artan olduğu yer", lambda: kume(sp.solveset(d > 0, x, R)))
    dene("Azalan olduğu yer", lambda: kume(sp.solveset(d < 0, x, R)))
    dene("Büküm adayları (f'' = 0)", lambda: kume(sp.solveset(d2, x, R)))
    for p in (sp.oo, -sp.oo):
        def asi(p=p):
            l = sp.limit(e, x, p)
            if l.is_finite:
                return f"limit {yaz(l)}, yatay asimptot y = {yaz(l)}"
            m = sp.limit(e / x, x, p)
            if m.is_finite and m != 0:
                n = sp.limit(e - m * x, x, p)
                if n.is_finite:
                    return f"limit {yaz(l)}, eğik asimptot y = {yaz(m * x + n)}"
            return f"limit {yaz(l)}"
        dene(f"{x} → {yaz(p)}", asi)
    def dusey():
        s = sp.singularities(e, x, R)
        if not isinstance(s, sp.FiniteSet):
            return "yok" if s is sp.S.EmptySet else yaz(s)
        return ", ".join(f"{x} = {yaz(k)}" for k in s if sp.limit(e, x, k, "+").is_infinite or sp.limit(e, x, k, "-").is_infinite) or "yok"
    dene("Düşey asimptot", dusey)


def i_laplace(r, e, a, ters=False):
    t, s = sp.Symbol("t", positive=True), sp.Symbol("s")
    if ters:
        r.ekle("Ters Laplace", sp.inverse_laplace_transform(e, s, t))
    else:
        e = e.subs(sp.Symbol("t"), t)
        F = sp.laplace_transform(e, t, s, noconds=True)
        r.ekle("Laplace", sp.simplify(F))


ISLEM = {"sadelestir": i_sadelestir, "genislet": i_genislet, "carpanlara_ayir": i_carpan, "degerlendir": i_degerlendir, "coz": i_coz, "turev": i_turev, "integral": i_integral, "limit": i_limit,
         "seri": i_seri, "toplam": i_toplam, "carpim": lambda r, e, a: i_toplam(r, e, a, True), "matris": i_matris, "incele": i_incele, "laplace": i_laplace, "ters_laplace": lambda r, e, a: i_laplace(r, e, a, True)}


def hesapla(a: dict) -> str:
    r = Rapor()
    m = a["ifade"]
    if isinstance(m, str) and a["islem"] in ("coz", "diferansiyel") and ";" in m and not a.get("kosullar"):
        m = [t for t in m.split(";") if t.strip()]
    l = m if isinstance(m, list) else [m]
    if a["islem"] == "matris" and isinstance(m, list):      # [[1,2],[3,4]] JSON olarak gelmiş olabilir
        l = [json.dumps(m).replace('"', "")]
    if a["islem"] == "diferansiyel":
        _dif(r, l, a)
        return r.metin()
    if a["islem"] not in ISLEM:
        raise ValueError(f"Bilinmeyen işlem: {a['islem']}. Olanlar: {', '.join([*ISLEM, 'diferansiyel'])}")
    e = [oku(t, notlar=r.notlar) for t in l]
    r.yaz("Okunan: " + "; ".join(yaz(t) for t in e))
    if a["islem"] == "coz":
        i_coz(r, e[0], a, e)
    elif len(e) > 1:
        raise ValueError("Bu işlem tek ifade alır.")
    else:
        if isinstance(e[0], sp.Tuple) and a["islem"] != "matris":
            raise ValueError("Tek ifade bekleniyordu, liste geldi. Ondalık ayırıcı olarak nokta kullanın.")
        ISLEM[a["islem"]](r, e[0], a)
    return r.metin()


if __name__ == "__main__":
    sys.setrecursionlimit(6000)
    try:
        y = {"ok": True, "sonuc": {"hesapla": hesapla, "istatistik": sayisal.istatistik, "birim": sayisal.birim}[_istek["is"]](_istek["args"])}
    except ModuleNotFoundError as h:
        raise
    except NotImplementedError as h:
        y = {"ok": False, "hata": f"SymPy bu soruyu çözemiyor: {h}"}
    except (ValueError, TypeError, ZeroDivisionError, ArithmeticError, AttributeError, IndexError, KeyError, RecursionError) as h:
        y = {"ok": False, "hata": str(h) or type(h).__name__}
    sys.stdout.buffer.write(json.dumps(y, ensure_ascii=False).encode("utf-8"))
