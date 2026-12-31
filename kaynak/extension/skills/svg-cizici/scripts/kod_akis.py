"""Python fonksiyonunu akış şeması tanımına çevirir.

Kod yalnızca okunur (ast ve tokenize), çalıştırılmaz. Fonksiyondaki # yorumları kutuların
açıklaması olur; yorum yoksa yalnızca kodun kendisi yazılır, açıklama uydurulmaz.
"""
from __future__ import annotations

import ast
import io
import re
import tokenize

EN_COK = 90


def _kac(m: str) -> str:
    """Mermaid tanımında tırnak içine güvenle girecek biçim."""
    k = {"&": "amp", "#": "num", '"': "quot", "\\": "bsol", "%": "percnt", "<": "lt", ">": "gt"}
    m = re.sub(r'[&#"\\%<>]', lambda x: f"#{k[x[0]]};", m)
    return m.replace("\n", "<br>")


class Akis:
    def __init__(self, kaynak: str, kod_goster=True):
        self.satir, self.kod, self.d, self.b, self.n = kaynak.split("\n"), kod_goster, [], [], 0
        self.yorum, self.dolu = {}, set()
        for t in tokenize.generate_tokens(io.StringIO(kaynak).readline):
            if t.type == tokenize.COMMENT:
                m = t.string.lstrip("#").strip()
                if m and not re.match(r"(noqa|type:|pylint|pragma|fmt:|!|-\*-|[-=*_~]{3,}$)", m):
                    self.yorum[t.start[0]] = m
            elif t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
                self.dolu.update(range(t.start[0], t.end[0] + 1))
        self.dongu, self.cikis = [], []       # (baş düğüm, break uçları); return uçları

    # ------------------------------------------------------------ yardımcılar
    def aciklama(self, s, son=None) -> str:
        """Deyimin hemen üstündeki yorum satırları ve aynı satırın sonundaki yorum."""
        i, ust = min([s.lineno, *(d.lineno for d in getattr(s, "decorator_list", []))]) - 1, []
        while i in self.yorum and i not in self.dolu:
            ust.insert(0, self.yorum[i])
            i -= 1
        yan = [self.yorum[k] for k in range(s.lineno, (son or s.lineno) + 1) if k in self.yorum and k in self.dolu]
        return " ".join(ust + yan)

    def metin(self, s) -> str:
        m = ast.get_source_segment("\n".join(self.satir), s) or ast.unparse(s)
        if m.count("\n") > 5 or any(k in self.yorum for k in range(s.lineno, (s.end_lineno or s.lineno) + 1)):
            m = ast.unparse(s)
        l = m.split("\n")
        pay = min((len(x) - len(x.lstrip()) for x in l[1:] if x.strip()), default=0)
        pay = min(pay, s.col_offset)
        l = [l[0]] + [x[pay:] for x in l[1:]]
        return "\n".join(l[:5] + (["…"] if len(l) > 5 else []))

    def dugum(self, acik, kod, sekil="kutu", renk="") -> str:
        self.n += 1
        if self.n > EN_COK:
            raise ValueError(f"Akış {EN_COK} kutuyu aşıyor. Daha küçük bir fonksiyon seçin veya kodu bölümlere ayırın.")
        ad = f"k{self.n}"
        kod = kod if self.kod or not acik else ""
        bas, son = {"kutu": ("[", "]"), "karar": ("{", "}"), "hap": ("([", "])"), "dongu": ("{{", "}}"), "alt": ("[[", "]]"), "veri": ("[/", "/]")}[sekil]
        self.d.append(f'{ad}{bas}"{_kac(acik)}{" | " + _kac(kod) if kod else ""}"{son}' + (f":::{renk}" if renk else ""))
        return ad

    def bagla(self, uclar, hedef):
        for a, e in uclar:
            self.b.append(f'{a} -->{f"|{e}|" if e else ""} {hedef}')

    # ------------------------------------------------------------ deyimler
    def blok(self, deyimler, uc):
        """uc: [(düğüm, etiket)] açık uçlar. Bloktan sonraki açık uçları döndürür."""
        birikim, bas = [], ""

        def bosalt(uc):
            nonlocal birikim, bas
            if birikim:
                girdi = all(re.match(r"(print|input)\(", m) or re.search(r"=\s*(int\(|float\()?input\(", m) for m in birikim)
                a = self.dugum(bas, "\n".join(birikim), "veri" if girdi else "kutu")
                self.bagla(uc, a)
                uc, birikim, bas = [(a, "")], [], ""
            return uc

        for i, s in enumerate(deyimler):
            if not uc:
                break                                                    # return veya break sonrasına ulaşılmaz
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str) and i == 0:
                continue                                                 # belge yazısı
            if isinstance(s, (ast.Pass, ast.Global, ast.Nonlocal, ast.Import, ast.ImportFrom)):
                continue
            f = getattr(self, "d_" + type(s).__name__, None)
            if f:
                uc = f(s, bosalt(uc))
                continue
            y, m = self.aciklama(s, s.end_lineno), self.metin(s)
            if birikim and (y or sum(x.count("\n") + 1 for x in birikim) + m.count("\n") + 1 > 4):
                uc = bosalt(uc)
            birikim.append(m)
            bas = bas or y
        return bosalt(uc)

    def d_If(self, s, uc):
        k = self.dugum(self.aciklama(s), ast.unparse(s.test), "karar")
        self.bagla(uc, k)
        evet = self.blok(s.body, [(k, "Evet")])
        return evet + (self.blok(s.orelse, [(k, "Hayır")]) if s.orelse else [(k, "Hayır")])

    def _dongu(self, s, uc, kod, giris, cikis):
        k = self.dugum(self.aciklama(s), kod, "dongu")
        self.bagla(uc, k)
        self.dongu.append((k, []))
        self.bagla(self.blok(s.body, [(k, giris)]), k)
        _, kir = self.dongu.pop()
        bit = [] if cikis is None else [(k, cikis)]
        return (self.blok(s.orelse, bit) if s.orelse and bit else bit) + kir

    def d_For(self, s, uc):
        return self._dongu(s, uc, f"for {ast.unparse(s.target)} in {ast.unparse(s.iter)}", "Sıradaki", "Bitti")

    d_AsyncFor = d_For

    def d_While(self, s, uc):
        sonsuz = isinstance(s.test, ast.Constant) and bool(s.test.value)
        return self._dongu(s, uc, f"while {ast.unparse(s.test)}", "" if sonsuz else "Evet", None if sonsuz else "Hayır")

    def d_Break(self, s, uc):
        self.dongu[-1][1].extend((a, e or "Çık") for a, e in uc)
        return []

    def d_Continue(self, s, uc):
        self.bagla(uc, self.dongu[-1][0])
        return []

    def d_Return(self, s, uc):
        a = self.dugum(self.aciklama(s, s.end_lineno), self.metin(s), "hap")
        self.bagla(uc, a)
        self.cikis.append(a)
        return []

    def d_Raise(self, s, uc):
        a = self.dugum(self.aciklama(s, s.end_lineno), self.metin(s), "hap", "kirmizi")
        self.bagla(uc, a)
        return []

    def d_Try(self, s, uc):
        ilk = self.n + 1
        govde = self.blok(s.body, uc)
        kaynak = f"k{ilk}" if self.n >= ilk else uc[0][0]
        son = self.blok(s.orelse, govde) if s.orelse and govde else govde
        for h in s.handlers:
            ad = ast.unparse(h.type) if h.type else "Her hata"
            k = self.dugum(self.aciklama(h), "except " + (ast.unparse(h.type) if h.type else "") + (f" as {h.name}" if h.name else ""), "kutu", "kirmizi")
            self.b.append(f'{kaynak} -.->|{"Hata" if len(ad) > 22 else ad}| {k}')
            son = son + self.blok(h.body, [(k, "")])
        return self.blok(s.finalbody, son) if s.finalbody and son else son

    d_TryStar = d_Try

    def d_With(self, s, uc):
        a = self.dugum(self.aciklama(s), "with " + ", ".join(map(ast.unparse, s.items)))
        self.bagla(uc, a)
        return self.blok(s.body, [(a, "")])

    d_AsyncWith = d_With

    def d_Match(self, s, uc):
        k = self.dugum(self.aciklama(s), "match " + ast.unparse(s.subject), "karar")
        self.bagla(uc, k)
        son, hepsi = [], False
        for c in s.cases:
            e = ast.unparse(c.pattern) + (f" if {ast.unparse(c.guard)}" if c.guard else "")
            hepsi |= e == "_"
            e = "Diğer" if e == "_" else re.sub(r"[|\[\]{}<>\"]", " ", e).strip()[:40]
            son += self.blok(c.body, [(k, e)])
        return son if hepsi else son + [(k, "Hiçbiri")]

    def d_FunctionDef(self, s, uc):
        a = self.dugum(self.aciklama(s) or "İç fonksiyon", f"def {s.name}({ast.unparse(s.args)})", "alt")
        self.bagla(uc, a)
        return [(a, "")]

    d_AsyncFunctionDef = d_FunctionDef

    def d_ClassDef(self, s, uc):
        a = self.dugum(self.aciklama(s) or "İç sınıf", f"class {s.name}", "alt")
        self.bagla(uc, a)
        return [(a, "")]


def fonksiyonlar(agac) -> dict:
    out = {}

    def gez(govde, on=""):
        for s in govde:
            if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out[on + s.name] = s
            elif isinstance(s, ast.ClassDef):
                gez(s.body, on + s.name + ".")
    gez(agac.body)
    return out


def cevir(kaynak: str, fonksiyon="", kod_goster=True) -> tuple[str, str]:
    """(akış tanımı, çizilen bölümün adı)"""
    kaynak = kaynak.replace("\r\n", "\n").replace("\ufeff", "").expandtabs(4).rstrip() + "\n"
    try:
        agac = ast.parse(kaynak)
        a = Akis(kaynak, kod_goster)
    except (SyntaxError, tokenize.TokenError) as e:
        raise ValueError(f"Python kodu okunamadı: {e}. Bu araç yalnızca Python okur; başka dilde akışı `sema_ciz` ile yazın.") from None
    F = fonksiyonlar(agac)
    if fonksiyon:
        ad = fonksiyon.strip().removesuffix("()")
        uyan = [k for k in F if k == ad or k.split(".")[-1] == ad]
        if len(uyan) != 1:
            raise ValueError((f"'{ad}' birden çok yerde var: " + ", ".join(uyan)) if uyan else f"'{ad}' bulunamadı. Dosyadaki fonksiyonlar: " + (", ".join(F) or "yok"))
        f = F[uyan[0]]
    else:
        ana = [s for s in agac.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)) and not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
        f = None if ana else next(iter(F.values()), None)
        if not ana and len(F) > 1:
            raise ValueError("Dosyada birden çok fonksiyon var. `fonksiyon` ile birini seçin: " + ", ".join(F))
        if not ana and not F:
            raise ValueError("Çizilecek kod yok.")
    if f:
        ad, bas = uyan[0] if fonksiyon else next(iter(F)), f"{f.name}({ast.unparse(f.args)})"
        belge = (ast.get_docstring(f) or "").strip().split("\n")[0]
        k = a.dugum(belge or "Başla", bas, "hap")
        uc = a.blok(f.body, [(k, "")])
    else:
        ad = "program"
        k = a.dugum("Başla", "", "hap")
        uc = a.blok([s for s in agac.body if s in ana], [(k, "")])
    if uc:
        a.bagla(uc, a.dugum("Bitti", "", "hap"))
    return "flowchart TD\n" + "\n".join(a.d + a.b), ad
