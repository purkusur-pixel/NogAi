"""Python kodunu satır satır çalıştırıp her adımda çağrı yığınını ve değişkenleri kaydeder. Ayrı süreçte çalışır."""
from __future__ import annotations

import ast
import builtins
import dis
import io
import json
import os
import sys
import threading

AD = "<kod>"
MODUL = {"math", "cmath", "random", "collections", "itertools", "functools", "heapq", "bisect", "json", "re", "datetime", "time", "statistics", "string", "dataclasses", "typing", "enum", "abc", "copy", "operator",
         "decimal", "fractions", "textwrap", "contextlib", "types", "asyncio", "numbers", "calendar", "array", "queue", "__future__"}
YASAK_AD = {"open", "exec", "eval", "compile", "__import__", "breakpoint", "globals", "vars", "help", "memoryview"}
YASAK_UYE = {"__subclasses__", "__globals__", "__builtins__", "__bases__", "__base__", "__mro__", "__code__", "__loader__", "__spec__", "__closure__", "__getattribute__", "__reduce__", "__reduce_ex__", "f_globals", "f_locals", "f_builtins", "f_back", "gi_frame", "cr_frame", "tb_frame",
             "create_subprocess_exec", "create_subprocess_shell", "open_connection", "start_server", "subprocess_exec", "subprocess_shell", "create_connection", "create_server", "sys", "os", "_os", "_sys", "modules"}


def denetle(kod: str) -> ast.Module:
    agac = ast.parse(kod, AD)
    for n in ast.walk(agac):
        ad = ""
        if isinstance(n, ast.Import):
            ad = next((a.name for a in n.names if a.name.split(".")[0] not in MODUL), "")
        elif isinstance(n, ast.ImportFrom):
            ad = (n.module or ".") if n.level or (n.module or "").split(".")[0] not in MODUL else next((a.name for a in n.names if a.name in YASAK_UYE), "")
        elif isinstance(n, ast.Name) and n.id in YASAK_AD:
            ad = n.id
        elif isinstance(n, ast.Attribute) and n.attr in YASAK_UYE:
            ad = n.attr
        if ad:
            raise ValueError(f"{n.lineno}. satır: '{ad}' adımlayıcıda kullanılamaz. Dosya, ağ ve sistem erişimi olmayan kısa örnekler çalıştırılır.")
    return agac


class Iz:
    def __init__(self, kod, enCok, girdiler):
        self.kod, self.satirlar, self.enCok = kod, kod.splitlines(), enCok
        self.adimlar, self.konsol, self.kesildi, self.hata = [], [], "", None
        self.bekleyen, self.no, self.canli, self.once = {}, {}, [], None
        self.cerceve_no, self.girdiler, self.son_hata = {}, list(girdiler), None
        self.yarim, self.bitti, self.kilit = "", False, threading.Lock()

    # -- değerleri yazma (kullanıcının __repr__ yöntemini çalıştırmaz)
    def numara(self, o):
        if id(o) not in self.no:
            self.no[id(o)] = len(self.no) + 1
            self.canli.append(o)
        return self.no[id(o)]

    def yaz(self, v, d=2, gor=()):
        if isinstance(v, str):
            return json.dumps(v if len(v) <= 120 else v[:119] + "…", ensure_ascii=False)
        if v is None or isinstance(v, (bool, float, complex, bytes)):
            return repr(v)[:120]
        if isinstance(v, int):
            return repr(v) if v.bit_length() < 400 else f"{v.bit_length()} bitlik tam sayı"
        if id(v) in gor:
            return "[döngüsel]"
        gor = (*gor, id(v))
        if isinstance(v, type):
            return f"class {v.__name__}"
        if callable(v) and hasattr(v, "__name__"):
            return f"{'lambda' if v.__name__ == '<lambda>' else 'ƒ ' + v.__name__}()"
        ad = type(v).__name__
        ic = lambda x: self.yaz(x, d - 1, gor)
        if isinstance(v, (list, tuple, set, frozenset, dict)) or ad == "deque":
            if d < 0:
                return "{…}" if isinstance(v, (dict, set, frozenset)) else "[…]"
            n = 12 if isinstance(v, dict) else 20
            l = []
            for i, x in enumerate(dict.items(v) if isinstance(v, dict) else v):
                if i >= n:
                    l.append(f"… +{len(v) - n}")
                    break
                l.append(f"{ic(x[0])}: {ic(x[1])}" if isinstance(v, dict) else ic(x))
            g = ", ".join(l)
            on = "" if type(v) in (list, tuple, dict, set) else ad + " "
            if isinstance(v, dict):
                return on + "{" + g + "}"
            if isinstance(v, (set, frozenset)):
                return on + ("{" + g + "}" if l else "set()")
            return on + (f"({g}{',' if len(v) == 1 else ''})" if isinstance(v, tuple) else f"[{g}]")
        if isinstance(v, BaseException):
            return f"{ad}: {', '.join(ic(a) for a in v.args)}"
        if type(v).__module__ == AD or type(v).__module__ == "__main__":
            a = getattr(v, "__dict__", None) or {k: getattr(v, k) for k in getattr(type(v), "__slots__", ()) if isinstance(k, str) and hasattr(v, k)}
            return f"{ad} {{…}}" if d < 0 else ad + " {" + ", ".join(f"{k}: {ic(x)}" for k, x in list(a.items())[:12]) + "}"
        if ad in ("generator", "coroutine", "range_iterator", "list_iterator", "map", "filter", "zip", "enumerate"):
            return {"generator": "üreteç", "coroutine": "coroutine"}.get(ad, ad)
        try:
            r = repr(v)
        except Exception:  # noqa: BLE001
            r = ad
        return r if len(r) <= 120 else r[:119] + "…"

    def goster(self, v):
        s = self.yaz(v)
        return s + f" #{self.numara(v)}" if not isinstance(v, (str, int, float, complex, bool, bytes, type(None), type, tuple, range)) and not callable(v) else s

    # -- kayıt
    def cerceve_adi(self, f):
        a = f.f_code.co_name
        if a == "<module>":
            return "Ana program"
        if "__qualname__" in f.f_locals:
            return f"class {a}"
        return {"<lambda>": "lambda", "<genexpr>": "üreteç ifadesi", "<listcomp>": "liste üreteci"}.get(a, a + "()")

    def durum(self, f):
        y = []
        while f:
            if f.f_code.co_filename == AD:
                d, serbest = [], set(f.f_code.co_freevars)
                # Modül düzeyindeki liste üreteci sırasında f_locals yalnızca üretecin değişkenini gösterir.
                for k, v in list({**f.f_globals, **f.f_locals}.items() if f.f_code.co_name == "<module>" else f.f_locals.items()):
                    if k.startswith("__") or k.startswith(".") or type(v).__name__ == "module":
                        continue
                    d.append([k, self.goster(v), "kapanış" if k in serbest else "yerel"])
                y.append({"no": self.cerceve_no.setdefault(f, len(self.cerceve_no) + 1), "ad": self.cerceve_adi(f), "satir": self.bekleyen.get(f) or f.f_lineno, "d": d})
            f = f.f_back
        return y[::-1]

    def kaydet(self, f, satir, metin):
        y = self.durum(f)
        if y:
            y[-1]["satir"] = satir
        fark = []
        if self.once:
            o = {c["no"]: {a: v for a, v, _ in c["d"]} for c in self.once[0]}
            if y and y[-1]["no"] in o:
                e = o[y[-1]["no"]]
                for a, v, _ in y[-1]["d"]:
                    if e.get(a) != v:
                        fark.append(f"{a} = {v}" if a not in e else f"{a}: {e[a]} → {v}")
            fark += [f"konsola yazıldı: {k['metin']}" for k in self.konsol[self.once[1]:]]
        self.adimlar.append({"satir": satir, "metin": ". ".join(t for t in (metin, "; ".join(fark[:4])) if t), "yigin": y, "konsol": len(self.konsol), "mikro": [], "makro": [], "saat": 0})
        self.once = (y, len(self.konsol))
        if len(self.adimlar) >= self.enCok:
            self.kesildi = f"Kod {self.enCok} adımdan sonra durduruldu. Sonsuz döngü olabilir ya da örnek uzundur."
            self.bitir()

    def kaynak(self, n):
        t = self.satirlar[n - 1].strip() if 0 < n <= len(self.satirlar) else ""
        return t if len(t) <= 60 else t[:59] + "…"

    def bosalt(self, f):
        n = self.bekleyen.get(f)
        if n:
            self.kaydet(f, n, self.kaynak(n))
        self.bekleyen[f] = None

    @staticmethod
    def islem(f):
        """Çerçeve yield ile mi, return ile mi, yoksa hatayla mı bırakıldı?"""
        if f.f_lasti < 0:
            return ""
        ad = dis.opname[f.f_code.co_code[f.f_lasti]]
        return "yield" if ad == "RESUME" or "YIELD_VALUE" in ad else "return" if "RETURN" in ad else ""

    def izle(self, f, olay, deger):
        if f.f_code.co_filename != AD:
            return None
        if olay == "call":
            if f.f_code.co_name != "<module>":
                self.kaydet(f, f.f_lineno, f"{self.cerceve_adi(f)} {'sürüyor' if f in self.bekleyen else 'çağrıldı' if '__qualname__' not in f.f_locals else 'tanımlanıyor'}")
            self.bekleyen[f] = None
        elif olay == "line":
            self.bosalt(f)
            self.bekleyen[f] = f.f_lineno
        elif olay == "return":
            n = self.bekleyen.get(f) or f.f_lineno
            op = self.islem(f)
            ana = f.f_code.co_name == "<module>"
            if ana:
                self.bosalt(f)
            elif self.son_hata and self.son_hata[0] is f and deger is None and op == "":
                self.kaydet(f, n, f"{self.cerceve_adi(f)} hatayla sonlandı")
            elif "__qualname__" in f.f_locals:
                self.bosalt(f)
            elif op == "yield" and not f.f_code.co_flags & 0x80:
                self.kaydet(f, n, f"yield: {self.goster(deger)} verildi, fonksiyon burada bekliyor")
            elif op == "yield":
                self.kaydet(f, n, f"await: {self.cerceve_adi(f)} burada bekliyor")
            else:
                self.kaydet(f, n, f"{self.cerceve_adi(f)} " + ("bitti (None döndürdü)" if deger is None else f"{self.goster(deger)} döndürdü"))
            if op == "yield":
                self.bekleyen[f] = None
        elif olay == "exception":
            t, v, _ = deger
            if not issubclass(t, (StopIteration, GeneratorExit, StopAsyncIteration)):
                ilk = not self.son_hata or self.son_hata[1] is not v
                self.son_hata = (f, v)
                if ilk:
                    self.kaydet(f, f.f_lineno, f"Hata oluştu: {self.yaz(v)}")
                    self.bekleyen[f] = None
        return self.izle

    def bitir(self):
        with self.kilit:
            if self.bitti:
                return
            self.bitti = True
            sys.settrace(None)
            if self.yarim:
                self.konsol.append({"tur": "log", "metin": self.yarim})
            y = json.dumps({"dil": "python", "kod": self.kod, "adimlar": self.adimlar, "konsol": self.konsol, "kesildi": self.kesildi, "hata": self.hata}, ensure_ascii=False)
            CIKIS.write(y.encode("utf-8", "replace"))
            CIKIS.flush()
            os._exit(0)


class Konsol(io.TextIOBase):
    def __init__(self, iz, tur):
        self.iz, self.tur = iz, tur

    def writable(self):
        return True

    def write(self, s):
        z = self.iz
        z.yarim += s
        *l, z.yarim = z.yarim.split("\n")
        z.konsol += [{"tur": self.tur, "metin": t[:2000]} for t in l]
        if len(z.konsol) > 500:
            z.kesildi = "Konsola 500 satırdan çok yazıldı, durduruldu."
            z.bitir()
        return len(s)


def main():
    istek = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    kod = istek["kod"].replace("\r\n", "\n")
    iz = Iz(kod, int(istek.get("enCokAdim") or 1000), istek.get("girdiler") or [])
    try:
        agac = denetle(kod)
        derlenen = compile(agac, AD, "exec")
    except (SyntaxError, ValueError) as e:
        iz.hata = {"metin": f"Yazım hatası: {e.msg}" if isinstance(e, SyntaxError) else str(e), "satir": getattr(e, "lineno", 0) or 0}
        iz.bitir()
    def sureDoldu():
        iz.kesildi = f"Kod {istek['sure']} saniyede bitmedi, durduruldu."
        try:
            iz.bitir()
        except RuntimeError:                  # kayıt sırasında liste değişti; bir kez daha dene
            iz.bitti = False
            iz.bitir()
    s = threading.Timer(float(istek.get("sure") or 10), sureDoldu)
    s.daemon = True
    s.start()
    sys.stdout, sys.stderr = Konsol(iz, "log"), Konsol(iz, "hata")

    def girdi(soru=""):
        if not iz.girdiler:
            raise EOFError("input() için değer verilmedi; girdiler listesini kullanın.")
        v = str(iz.girdiler.pop(0))
        print(f"{soru}{v}")
        return v
    b = {k: v for k, v in vars(builtins).items() if k not in YASAK_AD}
    asil = builtins.__import__

    def al(ad, *a, **k):
        if ad.split(".")[0] not in MODUL:
            raise ImportError(f"'{ad}' adımlayıcıda kullanılamaz")
        return asil(ad, *a, **k)
    b.update(input=girdi, __import__=al)
    sys.setrecursionlimit(max(400, min(1000, sys.getrecursionlimit())))
    g = {"__name__": "__main__", "__builtins__": b}
    try:
        sys.settrace(iz.izle)
        exec(derlenen, g)
    except SystemExit:
        pass
    except BaseException as e:  # noqa: BLE001 - kullanıcı kodunun her hatası gösterilir
        sys.settrace(None)
        t, satir = e.__traceback__, 0
        while t:
            if t.tb_frame.f_code.co_filename == AD:
                satir = t.tb_lineno
            t = t.tb_next
        iz.hata = {"metin": f"{type(e).__name__}: {e}", "satir": satir}
        iz.konsol.append({"tur": "hata", "metin": iz.hata["metin"]})
    sys.settrace(None)
    son = {**(iz.adimlar[-1] if iz.adimlar else {"yigin": [], "mikro": [], "makro": [], "saat": 0}), "satir": 0, "metin": "Program hatayla durdu" if iz.hata else "Program bitti"}
    son["konsol"] = len(iz.konsol) + bool(iz.yarim)
    iz.adimlar.append(son)
    iz.bitir()


if __name__ == "__main__":
    CIKIS = sys.stdout.buffer
    main()
