"""EVREN skill çalıştırıcısı. stdin'den tek JSON istek alır, stdout'a tek JSON yanıt yazar.

`python -I -X utf8 evren_runner.py` ile başlatılır. Skill'in kendi print çıktısı
yanıta karışmaz; stderr'e gider ve sohbette ilerleme olarak görünür.
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import inspect
import io
import json
import os
import sys
import time
import traceback
from pathlib import Path

BURASI = Path(__file__).resolve().parent
UST_SINIR = 40_000


class _Cift(io.TextIOBase):
    """print çıktısını hem saklar hem stderr'e canlı aktarır."""

    def __init__(self):
        self.parcalar: list[str] = []
        self.boyut = 0

    def writable(self):
        return True

    def write(self, s):
        if self.boyut < UST_SINIR:
            self.parcalar.append(s)
            self.boyut += len(s)
        sys.__stderr__.write(s)
        sys.__stderr__.flush()
        return len(s)

    def metin(self):
        return "".join(self.parcalar)[:UST_SINIR]


def _tara(kokler) -> dict:
    """Çıktı ve çalışma klasöründeki dosyaların zaman damgaları (sığ tarama)."""
    bulunan, sayac = {}, 0
    for kok, derin in kokler:
        kok = Path(kok)
        if not kok.is_dir():
            continue
        yigin = [(kok, 0)]
        while yigin and sayac < 4000:
            d, s = yigin.pop()
            try:
                girdiler = list(os.scandir(d))
            except OSError:
                continue
            for g in girdiler:
                sayac += 1
                if g.name.startswith(".") or g.name in ("node_modules", "__pycache__", "venv"):
                    continue
                try:
                    if g.is_dir(follow_symlinks=False):
                        if s < derin:
                            yigin.append((Path(g.path), s + 1))
                    else:
                        st = g.stat()
                        bulunan[os.path.realpath(g.path)] = (st.st_mtime_ns, st.st_size)
                except OSError:
                    pass
    return bulunan


def _cevir(deger, notasyon):
    """Modelin gönderdiği değeri fonksiyonun beklediği basit türe çevirir."""
    ad = notasyon if isinstance(notasyon, str) else getattr(notasyon, "__name__", "")
    try:
        if ad == "Path":
            return Path(deger)
        if ad == "int" and isinstance(deger, (str, float)):
            return int(float(deger))
        if ad == "float" and isinstance(deger, (str, int)):
            return float(deger)
        if ad == "bool" and isinstance(deger, str):
            return deger.strip().lower() in ("1", "true", "evet", "yes")
    except (TypeError, ValueError):
        pass
    return deger


def _fonksiyon_calistir(yol: Path, ad: str, args: dict):
    spec = importlib.util.spec_from_file_location("evren_skill_" + yol.stem.replace("-", "_"), yol)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    fn = getattr(mod, ad)
    params = inspect.signature(fn).parameters
    serbest = any(p.kind == p.VAR_KEYWORD for p in params.values())
    fazla = [k for k in args if k not in params]
    if fazla and not serbest:
        print(f"(bilinmeyen parametreler atlandı: {', '.join(fazla)})")
    gecerli = {k: _cevir(v, params[k].annotation) if k in params else v
               for k, v in args.items() if k in params or serbest}
    eksik = [n for n, p in params.items() if p.default is p.empty and n not in gecerli
             and p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
    if eksik:
        raise ValueError("Eksik parametre: " + ", ".join(eksik))
    sonuc = fn(**gecerli)
    if inspect.iscoroutine(sonuc):
        import asyncio
        sonuc = asyncio.run(sonuc)
    return sonuc


def _betik_argv(arac: dict, args: dict) -> list[str]:
    argv: list[str] = []
    for a in arac.get("argv") or []:
        if a["ad"] not in args or args[a["ad"]] in (None, ""):
            continue
        d = args[a["ad"]]
        if a.get("bayrak"):
            if a.get("anahtar"):          # store_true
                if d:
                    argv.append(a["bayrak"])
                continue
            argv.append(a["bayrak"])
        argv += [str(x) for x in d] if isinstance(d, list) else [str(d)]
    return argv + [str(x) for x in args.get("argumanlar") or []]


def _betik_calistir(yol: Path, arac: dict, args: dict) -> None:
    """Betiği `python dosya.py` gibi çalıştırır; istenirse üstteki sabitleri değiştirir."""
    agac = ast.parse(yol.read_text(encoding="utf-8-sig"), filename=str(yol))
    sabitler = {k: args[k] for k in arac.get("sabitler") or [] if args.get(k) not in (None, "")}
    for dugum in agac.body:
        hedef = None
        if isinstance(dugum, ast.Assign) and len(dugum.targets) == 1:
            hedef = dugum.targets[0]
        elif isinstance(dugum, ast.AnnAssign):
            hedef = dugum.target
        if isinstance(hedef, ast.Name) and hedef.id in sabitler:
            dugum.value = ast.copy_location(ast.Constant(sabitler.pop(hedef.id)), dugum)
    ast.fix_missing_locations(agac)
    sys.argv = [str(yol)] + _betik_argv(arac, args)
    try:
        exec(compile(agac, str(yol), "exec"), {"__name__": "__main__", "__file__": str(yol)})
    except SystemExit as e:
        if e.code not in (None, 0):
            raise RuntimeError(f"Betik {e.code} ile çıktı") from None


def main() -> None:
    istek = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    sys.stdin = io.StringIO("")
    baglam = istek.get("baglam") or {}
    skill = Path(istek["skill_klasoru"]).resolve()
    arac = istek["arac"]
    args = istek.get("args") or {}

    yol = (skill / arac["dosya"]).resolve()
    if skill not in yol.parents:
        raise PermissionError("Araç dosyası skill klasörünün dışında.")

    # Öncelik: skill'in kendi dosyaları, skill'e özel kütüphaneler, SDK.
    sys.path[:0] = [str(yol.parent), str(skill)] + [
        p for p in [istek.get("kutuphane")] if p and os.path.isdir(p)] + [str(BURASI)]
    os.environ.setdefault("MPLBACKEND", "Agg")
    import evren_sdk

    baglam["llm"] = istek.get("llm")
    evren_sdk._kur(baglam)
    cikti = evren_sdk.cikti_klasoru()
    calisma = evren_sdk.calisma_klasoru()
    os.chdir(calisma)

    kokler = [(cikti, 2), (calisma, 0)]
    once, basla = _tara(kokler), time.time_ns() - 2_000_000_000
    yakala = _Cift()
    yanit: dict = {}
    with contextlib.redirect_stdout(yakala):
        try:
            if arac.get("tur") == "betik":
                _betik_calistir(yol, arac, args)
                sonuc = None
            else:
                sonuc = _fonksiyon_calistir(yol, arac["fonksiyon"], args)
            if sonuc is not None and not isinstance(sonuc, str):
                sonuc = str(sonuc) if isinstance(sonuc, Path) else json.dumps(
                    sonuc, ensure_ascii=False, default=str, indent=1)
            yanit = {"ok": True, "sonuc": (sonuc or "")[:int(istek.get("sinir") or UST_SINIR)]}
        except ModuleNotFoundError as e:
            yanit = {"ok": False, "hata": f"Eksik Python kütüphanesi: {e.name}", "eksik": e.name}
        except BaseException as e:  # noqa: BLE001 - kullanıcı kodunun her hatası raporlanır
            iz = traceback.extract_tb(e.__traceback__)
            yer = next((f"{Path(f.filename).name}:{f.lineno}" for f in reversed(iz)
                        if str(skill) in f.filename), "")
            yanit = {"ok": False, "hata": f"{type(e).__name__}: {e}" + (f" ({yer})" if yer else "")}
    yanit["cikti"] = yakala.metin()
    yanit["kullanim"] = evren_sdk._kullanim
    simdi = _tara(kokler)
    # Üst klasördekiler ve bu çağrıda yazılanlar öne gelir; tarihi korunarak kopyalananlar asıl çıktıyı listeden düşürmesin.
    yeni = sorted((k for k, v in simdi.items() if once.get(k) != v), key=lambda k: (len(Path(k).parts), simdi[k][0] < basla, simdi[k][0]))
    yanit["dosyalar"], yanit["dosya_sayisi"] = yeni[:30], len(yeni)
    sys.__stdout__.write(json.dumps(yanit, ensure_ascii=False))
    sys.__stdout__.flush()


if __name__ == "__main__":
    main()
