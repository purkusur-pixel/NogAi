"""Türev, integral, denklem ve matris işlemleri için adım adım çözüm metni üretir. Sayıları SymPy hesaplar."""
from __future__ import annotations

import sympy as sp

from yazim import yaz

TEMEL = {sp.sin: "(sin u)' = cos u", sp.cos: "(cos u)' = -sin u", sp.tan: "(tan u)' = 1 + tan² u", sp.cot: "(cot u)' = -(1 + cot² u)", sp.exp: "(e^u)' = e^u", sp.log: "(ln u)' = 1/u",
         sp.asin: "(arcsin u)' = 1/√(1-u²)", sp.acos: "(arccos u)' = -1/√(1-u²)", sp.atan: "(arctan u)' = 1/(1+u²)", sp.sec: "(sec u)' = sec u · tan u", sp.csc: "(csc u)' = -csc u · cot u",
         sp.sinh: "(sinh u)' = cosh u", sp.cosh: "(cosh u)' = sinh u", sp.tanh: "(tanh u)' = 1 - tanh² u"}


def turev(f, x, out=None, d=0):
    """Kural kural türev. Döndürdüğü liste girintili satırlardır."""
    out = [] if out is None else out
    ek = lambda m: out.append("  " * d + "- " + m) if len(out) < 60 else None
    g = lambda e: yaz(e)
    s = sp.diff(f, x)
    if not f.has(x):
        ek(f"Sabitin türevi: ({g(f)})' = 0")
    elif f == x:
        ek(f"({g(x)})' = 1")
    elif f.is_Add:
        ek(f"Toplam kuralı, her terimin türevi ayrı alınır: {g(f)}")
        for t in f.as_ordered_terms():
            if t.has(x):
                turev(t, x, out, d + 1)
        ek(f"Toplam: {g(s)}")
    elif f.is_Mul:
        c, k = f.as_independent(x)
        pay, payda = k.as_numer_denom()
        if c != 1:
            ek(f"Sabit çarpan dışarı alınır: {g(c)} · ({g(k)})'")
            turev(k, x, out, d + 1)
        elif payda.has(x) and pay.has(x):
            ek(f"Bölüm kuralı (u/v)' = (u'v - uv')/v²: u = {g(pay)}, v = {g(payda)}")
            turev(pay, x, out, d + 1)
            turev(payda, x, out, d + 1)
        else:
            u, v = k.as_two_terms()
            ek(f"Çarpım kuralı (u·v)' = u'v + uv': u = {g(u)}, v = {g(v)}")
            turev(u, x, out, d + 1)
            turev(v, x, out, d + 1)
        ek(f"Sonuç: {g(s)}")
    elif f.is_Pow and not isinstance(f, sp.exp):
        u, n = f.base, f.exp
        if not n.has(x):
            ek(f"Kuvvet kuralı (u^n)' = n·u^(n-1){'' if u == x else '·u'+chr(39)}: u = {g(u)}, n = {g(n)} → {g(s)}")
            if u != x:
                turev(u, x, out, d + 1)
        elif not u.has(x):
            ek(f"Üstel kural (a^u)' = a^u·ln a·u': a = {g(u)}, u = {g(n)} → {g(s)}")
            if n != x:
                turev(n, x, out, d + 1)
        else:
            ek(f"Logaritmik türev: {g(f)} = e^({g(n)}·ln({g(u)}))")
            turev(n * sp.log(u), x, out, d + 1)
            ek(f"Sonuç: {g(s)}")
    elif f.is_Function and len(f.args) == 1:
        u = f.args[0]
        ek(f"{TEMEL.get(f.func, 'Temel türev')}{'' if u == x else ', zincir kuralı ile u' + chr(39) + ' çarpılır'}: ({g(f)})' = {g(s)}")
        if u != x:
            turev(u, x, out, d + 1)
    else:
        ek(f"({g(f)})' = {g(s)}")
    return out


INTEGRAL = {
    "ConstantRule": "Sabitin integrali", "ConstantTimesRule": "Sabit çarpan dışarı alınır", "PowerRule": "Kuvvet kuralı ∫x^n = x^(n+1)/(n+1)", "AddRule": "Terimler ayrı integrallenir", "URule": "Değişken değiştirme",
    "PartsRule": "Kısmi integrasyon ∫u dv = uv - ∫v du", "CyclicPartsRule": "Yinelenen kısmi integrasyon", "TrigSubstitutionRule": "Trigonometrik değişken değiştirme", "ReciprocalRule": "∫1/x = ln x", "ExpRule": "Üstel fonksiyon",
    "SinRule": "∫sin x = -cos x", "CosRule": "∫cos x = sin x", "ArctanRule": "Arktanjant kuralı", "ArcsinRule": "Arksinüs kuralı", "RewriteRule": "İfade yeniden yazılır", "CompleteSquareRule": "Kareye tamamlanır",
    "Sec2Rule": "∫sec² x = tan x", "Csc2Rule": "∫csc² x = -cot x", "SecTanRule": "∫sec x·tan x = sec x", "CscCotRule": "∫csc x·cot x = -csc x", "NestedPowRule": "Kuvvet kuralı", "PiecewiseRule": "Duruma göre ayrılır", "AlternativeRule": "",
    "SinhRule": "∫sinh x = cosh x", "CoshRule": "∫cosh x = sinh x", "SqrtQuadraticRule": "Karekök içinde ikinci derece ifade", "ReciprocalSqrtQuadraticRule": "1/√(ikinci derece) kuralı"}


def integral(f, x):
    """manualintegrate kural ağacını Türkçe satırlara çevirir; elle çözüm yoksa None."""
    from sympy.integrals.manualintegrate import DontKnowRule, integral_steps
    kural = integral_steps(f, x)
    if kural.contains_dont_know():
        return None
    out = []

    def gez(r, d):
        if len(out) > 50 or isinstance(r, DontKnowRule):
            return
        ad = type(r).__name__
        if ad == "AlternativeRule":
            return gez(r.alternatives[0], d)
        ek = ""
        if ad == "URule":
            ek = f": {yaz(r.u_var)} = {yaz(r.u_func)}"
        elif ad == "PartsRule":
            ek = f": u = {yaz(r.u)}, dv = {yaz(r.dv)} d{x}"
        elif ad == "TrigSubstitutionRule":
            ek = f": {x} = {yaz(r.func)}"
        elif ad == "RewriteRule":
            ek = f": {yaz(r.rewritten)}"
        elif ad == "ConstantTimesRule":
            ek = f": {yaz(r.constant)}"
        try:
            sonuc = f" = {yaz(r.eval())}"
        except Exception:  # noqa: BLE001 - ara sonuç yazılamıyorsa adım yine gösterilir
            sonuc = ""
        out.append("  " * d + f"- {INTEGRAL.get(ad, 'Temel integral kuralı')}{ek}  |  ∫({yaz(r.integrand)}) d{yaz(r.variable)}{sonuc}")
        for alt in ("substeps", "substep", "v_step", "second_step", "parts_rules"):
            a = getattr(r, alt, None)
            for s in a if isinstance(a, list) else [a] if a is not None else []:
                if hasattr(s, "integrand"):
                    gez(s, d + 1)
    gez(kural, 0)
    return out


def denklem(sol, x):
    """sol = 0 biçimindeki polinomun çözüm adımları; polinom değilse None."""
    pay, payda = sp.fraction(sp.together(sol))
    if not pay.is_polynomial(x):
        return None
    out = []
    if payda.has(x):
        out.append(f"- Paydalar eşitlenir, pay sıfır olmalı: {yaz(sp.expand(pay))} = 0  (payda {yaz(payda)} ≠ 0)")
    p = sp.Poly(sp.expand(pay), x)
    n, k = p.degree(), [sp.nsimplify(c) if c.is_Float else c for c in p.all_coeffs()]
    out.append(f"- Standart biçim: {yaz(p.as_expr())} = 0")
    if n == 1:
        a, b = k
        out += [f"- Sabit karşıya geçer: {yaz(a * x)} = {yaz(-b)}", f"- {yaz(a)} ile bölünür: {x} = {yaz(sp.simplify(-b / a))}"]
    elif n == 2:
        a, b, c = k
        D = sp.simplify(b ** 2 - 4 * a * c)
        out += [f"- a = {yaz(a)}, b = {yaz(b)}, c = {yaz(c)}", f"- Diskriminant: Δ = b² - 4ac = {yaz(D)}"]
        if D.is_number:
            out.append("- Δ > 0: iki farklı gerçek kök" if D.is_positive else "- Δ = 0: çift katlı tek kök" if D == 0 else "- Δ < 0: gerçek kök yok, karmaşık iki kök")
        out.append(f"- x = (-b ± √Δ)/(2a) = ({yaz(-b)} ± {yaz(sp.sqrt(D))})/{yaz(2 * a)}")
    elif n > 2:
        c = sp.factor(p.as_expr())
        if not c.is_Mul and not c.is_Pow:
            return None
        out.append(f"- Çarpanlara ayrılır: {yaz(c)} = 0")
        for u, us in sp.factor_list(p.as_expr(), x)[1]:
            out.append(f"- {yaz(u)} = 0{f' ({us} katlı)' if us > 1 else ''} → " + ", ".join(f"{x} = {yaz(r)}" for r in sp.roots(u, x)) if sp.roots(u, x) else f"- {yaz(u)} = 0 kökleri sayısal bulunur")
    return out


def _mat(m):
    return "[" + "; ".join(", ".join(yaz(e) for e in m.row(i)) for i in range(m.rows)) + "]"


def satir_indirgeme(m, sutun=None):
    """Gauss-Jordan. (indirgenmiş matris, adımlar)"""
    m, out, r = sp.Matrix(m), [], 0
    sutun = m.cols if sutun is None else sutun
    for c in range(sutun):
        if r >= m.rows:
            break
        p = next((i for i in range(r, m.rows) if sp.simplify(m[i, c]) != 0), None)
        if p is None:
            continue
        if p != r:
            m.row_swap(p, r)
            out.append(f"- S{r + 1} ↔ S{p + 1}: {_mat(m)}")
        if (d := m[r, c]) != 1:
            m[r, :] = (m[r, :] / d).applyfunc(sp.simplify)
            out.append(f"- S{r + 1} ← S{r + 1} / ({yaz(d)}): {_mat(m)}")
        for i in range(m.rows):
            if i != r and (k := sp.simplify(m[i, c])) != 0:
                m[i, :] = (m[i, :] - k * m[r, :]).applyfunc(sp.simplify)
                out.append(f"- S{i + 1} ← S{i + 1} - ({yaz(k)})·S{r + 1}: {_mat(m)}")
        r += 1
    return m, out[:40]


def hopital(f, x, a, yon):
    """0/0 veya ∞/∞ belirsizliğinde L'Hôpital adımları."""
    pay, payda = sp.fraction(sp.together(f))
    out = []
    if not payda.has(x) and pay.is_Mul:          # 0·∞ belirsizliği bölüme çevrilir
        buyuk = [t for t in pay.args if sp.limit(t, x, a, yon).is_infinite]
        kalan = sp.Mul(*[t for t in pay.args if t not in buyuk])
        if buyuk and sp.limit(kalan, x, a, yon) == 0:
            pay, payda = sp.Mul(*buyuk) / payda, 1 / kalan
            out.append(f"- 0·∞ belirsizliği bölüm olarak yazılır: ({yaz(pay)}) / ({yaz(payda)})")
    for _ in range(5):
        p, q = sp.limit(pay, x, a, yon), sp.limit(payda, x, a, yon)
        if not ((p == 0 and q == 0) or (p.is_infinite and q.is_infinite)):
            if out:
                out.append(f"- Belirsizlik kalktı: pay → {yaz(p)}, payda → {yaz(q)}")
            return out or [f"- Belirsizlik yok: pay → {yaz(p)}, payda → {yaz(q)}"]
        pay2, payda2 = sp.diff(pay, x), sp.diff(payda, x)
        out.append(f"- {'0/0' if p == 0 else '∞/∞'} belirsizliği, L'Hôpital: ({yaz(pay)})' / ({yaz(payda)})' = ({yaz(pay2)}) / ({yaz(payda2)})")
        pay, payda = sp.fraction(sp.together(sp.simplify(pay2 / payda2)))
    return out
