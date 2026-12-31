"""İfadeleri okunur düz metne ve LaTeX'e çevirir."""
from __future__ import annotations

import re

import sympy as sp
from sympy.printing.str import StrPrinter


class _Yaz(StrPrinter):
    def _print_log(self, e):
        return f"ln({self._print(e.args[0])})"

    def _print_Exp1(self, e):
        return "e"

    def _print_exp(self, e):
        return self._print_Pow(sp.Pow(sp.Symbol("e"), e.args[0], evaluate=False))

    def _print_ImaginaryUnit(self, e):
        return "i"

    def _print_Infinity(self, e):
        return "∞"

    def _print_NegativeInfinity(self, e):
        return "-∞"

    def _print_Pi(self, e):
        return "π"

    def _print_Abs(self, e):
        return f"|{self._print(e.args[0])}|"

    def _print_Relational(self, e):
        return f"{self._print(e.lhs)} {({'==': '=', '!=': '≠', '<=': '≤', '>=': '≥'}).get(e.rel_op, e.rel_op)} {self._print(e.rhs)}"

    def _print_EmptySet(self, e):
        return "boş küme"

    def _print_Reals(self, e):
        return "bütün gerçek sayılar"

    def _print_Interval(self, i):
        return f"{'(' if i.left_open else '['}{self._print(i.start)}, {self._print(i.end)}{')' if i.right_open else ']'}"

    def _print_Union(self, e):
        return " ∪ ".join(self._print(a) for a in e.args)

    def _print_ImageSet(self, e):
        return f"{{{self._print(e.lamda.expr)} : {self._print(e.lamda.variables[0])} tam sayı}}"

    def _print_Derivative(self, e):
        (v, n), = e.variable_count if len(e.variable_count) == 1 else ((None, 0),)
        return self._print(e.expr.func(*e.expr.args)).replace("(", "'" * int(n) + "(", 1) if v is not None and int(n) < 4 else super()._print_Derivative(e)

    def _print_Integral(self, e):
        s = e.limits[0]
        return f"∫{'' if len(s) < 3 else f'[{self._print(s[1])}..{self._print(s[2])}]'}({self._print(e.function)}) d{s[0]}"


def yaz(e) -> str:
    s = _Yaz().doprint(e)
    return re.sub(r"\b_([a-z])\b", r"\1", s.replace("**", "^").replace("lamda", "λ"))


def latex(e) -> str:
    return sp.latex(e, ln_notation=True)


def sayi(e, n=12) -> str | None:
    """Sayısal değer; ifade zaten kısa bir tam sayı veya ondalıksa None."""
    try:
        if not e.is_number or e.is_Integer or e in (sp.oo, -sp.oo, sp.zoo, sp.nan):
            return None
        v = sp.N(e, n)
        if not v.is_number or v.has(sp.Integral, sp.Sum, sp.Limit):
            return None
        return ondalik(v, n)
    except (TypeError, ValueError, AttributeError):
        return None


def ondalik(v, n=12) -> str:
    v = sp.sympify(v)
    re_, im_ = v.as_real_imag()
    f = lambda t: (f"{float(t):.{n}g}" if abs(t) < 1e300 else str(t))
    if abs(im_) > 1e-12 * max(1, abs(re_)):
        return f"{f(re_)} {'-' if im_ < 0 else '+'} {f(abs(im_))}i" if abs(re_) > 1e-14 else f"{f(im_)}i"
    return f(re_)
