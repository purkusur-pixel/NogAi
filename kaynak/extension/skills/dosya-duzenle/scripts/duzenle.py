"""Dosya düzenleme: klasörü tarar, taşıma planı yazar, onayla uygular, geri alır. Hiçbir dosyayı silmez, üzerine yazmaz."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from evren_sdk import calisma_klasoru, cikti_yolu, girdi_yolu

TUR = {"Belgeler": ".pdf .doc .docx .odt .rtf .txt .md .epub .udf", "Tablolar": ".xls .xlsx .xlsm .csv .ods .tsv", "Sunumlar": ".ppt .pptx .odp .key",
       "Görseller": ".jpg .jpeg .png .gif .webp .bmp .tif .tiff .svg .heic .psd .ai", "Videolar": ".mp4 .mov .mkv .avi .webm .m4v", "Sesler": ".mp3 .wav .m4a .flac .ogg .aac .opus",
       "Arşivler": ".zip .rar .7z .tar .gz .xz", "Kurulum dosyaları": ".exe .msi .dmg .pkg .deb .rpm .appimage .apk", "Kod ve veri": ".py .js .ts .html .css .json .xml .sql .ipynb .r .m .c .cpp .java"}
UZANTI = {u: t for t, l in TUR.items() for u in l.split()}
PROJE = {".git", "package.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "pom.xml", ".hg", ".svn"}
SINIR = 20000
YASAK_AD = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def _kayit() -> Path:
    return calisma_klasoru() / ".nogai" / "dosya-duzenle"


def _kok(klasor: str) -> Path:
    p = girdi_yolu(klasor or ".").resolve()
    if not p.is_dir():
        raise ValueError("Klasör yolu verin.")
    ev = Path.home().resolve()
    yasak = [ev, *ev.parents, *[Path(os.environ[k]).resolve() for k in ("SYSTEMROOT", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA", "APPDATA", "LOCALAPPDATA") if os.environ.get(k)]]
    if p in yasak or any(str(p) == x or str(p).startswith(x + "/") for x in ("/usr", "/etc", "/bin", "/lib", "/System", "/Library", "/Applications")):
        raise ValueError("Bu klasör sistem veya ana kullanıcı klasörü; düzenlenmez. İçindeki tek bir klasörü verin (örnek: İndirilenler).")
    return p


def _dosyalar(kok: Path, alt: bool) -> tuple[list[Path], list[str]]:
    """Dosyalar ve dokunulmayan proje klasörleri. Gizli dosyalar, bağlar ve yazılım projeleri atlanır."""
    l, proje = [], []
    for d, kl, ds in os.walk(kok):
        y = Path(d)
        if y != kok and (PROJE & ({*kl} | {*ds})):
            proje.append(y.relative_to(kok).as_posix())
            kl[:] = []
            continue
        kl[:] = sorted(k for k in kl if not k.startswith(".") and not (y / k).is_symlink()) if alt else []
        l += [y / f for f in sorted(ds) if not f.startswith((".", "~$")) and f.lower() not in ("desktop.ini", "thumbs.db") and not (y / f).is_symlink()]
        if len(l) > SINIR:
            raise ValueError(f"Klasörde {SINIR} dosyadan fazlası var. Daha dar bir klasör verin.")
    return l, proje


def _ozet(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while v := f.read(1 << 20):
            h.update(v)
    return h.hexdigest()


def _boy(n: float) -> str:
    for b in ("B", "KB", "MB"):
        if n < 1000:
            return f"{n:.0f} {b}"
        n /= 1000
    return f"{n:.1f} GB"


def dosya_tara(klasor: str = ".", alt_klasorler: bool = True, yinelenen: bool = True, en_cok: int = 200) -> str:
    kok = _kok(klasor)
    l, proje = _dosyalar(kok, alt_klasorler)
    if not l:
        return "Düzenlenecek dosya yok."
    st = {p: p.stat() for p in l}
    tur = defaultdict(lambda: [0, 0])
    for p in l:
        t = tur[UZANTI.get(p.suffix.lower(), "Diğer")]
        t[0] += 1
        t[1] += st[p].st_size
    s = [f"{kok}: {len(l)} dosya, {_boy(sum(x.st_size for x in st.values()))}", "", *[f"- {t}: {n} dosya, {_boy(b)}" for t, (n, b) in sorted(tur.items(), key=lambda x: -x[1][0])]]
    if proje:
        s += ["", "Yazılım projesi olduğu için dokunulmayan klasörler: " + ", ".join(proje[:20])]
    if yinelenen:
        boy = defaultdict(list)
        for p in l:
            if st[p].st_size:
                boy[st[p].st_size].append(p)
        aday = [g for g in boy.values() if len(g) > 1]
        print(f"Yinelenen dosyalar aranıyor ({sum(map(len, aday))} aday)", file=sys.__stderr__, flush=True)
        ay = defaultdict(list)
        for g in aday:
            for p in g:
                try:
                    ay[_ozet(p)].append(p)
                except OSError:
                    continue
        if c := [g for g in ay.values() if len(g) > 1]:
            s += ["", f"## İçeriği aynı olan dosyalar ({len(c)} grup, fazlası {_boy(sum(st[g[0]].st_size * (len(g) - 1) for g in c))})"]
            s += ["- " + " = ".join(p.relative_to(kok).as_posix() for p in sorted(g, key=lambda p: st[p].st_mtime)) for g in sorted(c, key=lambda g: -st[g[0]].st_size)[:40]]
    en_cok = max(10, min(int(en_cok), 1000))
    s += ["", f"## Dosyalar (ilk {min(en_cok, len(l))})", *[f"- {p.relative_to(kok).as_posix()} · {datetime.fromtimestamp(st[p].st_mtime):%Y-%m-%d} · {_boy(st[p].st_size)}" for p in l[:en_cok]]]
    return "\n".join(s)


def _hedef(kok: Path, s: str) -> Path:
    parca = [x for x in s.replace("\\", "/").split("/") if x]
    if not parca or Path(s).is_absolute() or re.match(r"[A-Za-z]:", s):
        raise ValueError(f"Hedef klasöre göre yazılmalı: {s}")
    for x in parca:
        if x in (".", "..") or re.search(r'[<>:"|?*\x00-\x1f]', x) or x.endswith((" ", ".")) or x.split(".")[0].lower() in YASAK_AD or len(x.encode()) > 240:
            raise ValueError(f"Geçersiz ad: {x}")
    return kok.joinpath(*parca)


def _ayri(h: Path, dolu: set[str]) -> Path:
    y, n = h, 2
    while str(y).casefold() in dolu or y.exists():
        y = h.with_name(f"{h.stem} ({n}){h.suffix}")
        n += 1
    return y


def dosya_plan(klasor: str = ".", kural: str = "", tasimalar: list | None = None, alt_klasorler: bool = False) -> str:
    kok = _kok(klasor)
    is_, dolu, alinan = [], set(), set()

    def ekle(k: Path, h: Path) -> None:
        if h == k:
            return
        if k in alinan:
            raise ValueError(f"Dosya iki kez yazılmış: {k.name}")
        alinan.add(k)
        h = _ayri(h, dolu) if str(h).casefold() != str(k).casefold() else h     # yalnızca harf büyüklüğü değişiyorsa çakışma değildir
        dolu.add(str(h).casefold())
        is_.append([k.relative_to(kok).as_posix(), h.relative_to(kok).as_posix(), k.stat().st_size])
    if tasimalar:
        for t in tasimalar:
            k = kok / str(t["kaynak"])
            if not k.is_file() or k.is_symlink() or kok not in k.resolve().parents:
                raise ValueError(f"Dosya klasörde yok: {t['kaynak']}")
            h = _hedef(kok, str(t["hedef"]))
            if h.suffix.lower() != k.suffix.lower():
                raise ValueError(f"Uzantı değiştirilemez: {t['kaynak']} -> {t['hedef']}")
            ekle(k, h)
    elif kural in ("tur", "ay", "yil"):
        for p in _dosyalar(kok, alt_klasorler)[0]:
            d = datetime.fromtimestamp(p.stat().st_mtime)
            g = UZANTI.get(p.suffix.lower(), "Diğer") if kural == "tur" else f"{d:%Y}" if kural == "yil" else f"{d:%Y-%m}"
            if p.parent != kok / g:
                ekle(p, kok / g / p.name)
    else:
        raise ValueError("kural: tur, ay veya yil yazın ya da tasimalar listesini verin.")
    if not is_:
        return "Taşınacak dosya yok, klasör zaten bu düzende."
    kimlik = datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]
    _kayit().mkdir(parents=True, exist_ok=True)
    (_kayit() / f"{kimlik}.json").write_text(json.dumps({"kok": str(kok), "is": is_, "yapilan": [], "durum": "plan"}, ensure_ascii=False), "utf-8")
    y = cikti_yolu("tasima-plani", "csv")
    with open(y, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows([["Şimdiki yer", "Yeni yer"], *[x[:2] for x in is_]])
    g = defaultdict(int)
    for x in is_:
        g[str(Path(x[1]).parent.as_posix())] += 1
    return "\n".join([f"Plan {kimlik}: {len(is_)} dosya taşınacak. Henüz hiçbir şey değişmedi.", "", *[f"- {k if k != '.' else '(ana klasör)'}: {n} dosya" for k, n in sorted(g.items())], "", "Örnekler:",
                      *[f"- {a} -> {b}" for a, b, _ in is_[:25]], "", f"Tam liste: {y.name}. Kullanıcı uygun bulursa dosya_uygula çağırın."])


def _tasi(k: Path, h: Path) -> None:
    h.parent.mkdir(parents=True, exist_ok=True)
    if h.exists() and not (k.exists() and os.path.samefile(k, h)):
        raise FileExistsError("hedefte aynı adda dosya var")
    os.rename(k, h)


def _oku(plan: str) -> tuple[Path, dict]:
    if not re.fullmatch(r"\d{8}-\d{6}-\d{3}", plan.strip()):
        raise ValueError("Plan numarasını yazın.")
    p = _kayit() / f"{plan.strip()}.json"
    if not p.is_file():
        raise ValueError("Bu numarada plan yok.")
    return p, json.loads(p.read_text("utf-8"))


def dosya_uygula(plan: str) -> str:
    p, g = _oku(plan)
    if g["durum"] != "plan":
        raise ValueError("Bu plan zaten uygulanmış.")
    kok, hata = _kok(g["kok"]), []
    try:
        for k, h, boy in g["is"]:
            try:
                a = kok / k
                if not a.is_file() or a.stat().st_size != boy:
                    raise OSError("dosya plandan sonra değişmiş veya taşınmış")
                _tasi(a, kok / h)
                g["yapilan"].append([k, h])
            except OSError as e:
                hata.append(f"{k}: {e.strerror or e}")
    finally:      # yarıda kesilse de geri alınabilsin
        g["durum"] = "uygulandi"
        p.write_text(json.dumps(g, ensure_ascii=False), "utf-8")
    return f"{len(g['yapilan'])} dosya taşındı. Geri almak için: dosya_geri_al, plan {plan}." + ("\n\nTaşınamayanlar:\n- " + "\n- ".join(hata[:40]) if hata else "")


def dosya_geri_al(plan: str) -> str:
    p, g = _oku(plan)
    if g["durum"] != "uygulandi":
        raise ValueError("Bu plan uygulanmamış veya zaten geri alınmış.")
    kok, hata, kalan, n = _kok(g["kok"]), [], [], 0
    for k, h in reversed(g["yapilan"]):
        try:
            _tasi(kok / h, kok / k)
            n += 1
            d = (kok / h).parent
            while d != kok and not any(d.iterdir()):     # yalnızca boşalan klasör kaldırılır
                d.rmdir()
                d = d.parent
        except OSError as e:
            kalan.insert(0, [k, h])
            hata.append(f"{h}: {e.strerror or e}")
    g["yapilan"], g["durum"] = kalan, "uygulandi" if kalan else "geri alindi"
    p.write_text(json.dumps(g, ensure_ascii=False), "utf-8")
    return f"{n} dosya eski yerine döndü." + ("\n\nDönemeyenler:\n- " + "\n- ".join(hata[:40]) if hata else "")
