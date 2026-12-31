"""Paketlerin okunması: kurulu sürümler, güncel sürümler, güvenlik bildirimleri (PyPI, npm, NuGet resmi kaynakları)."""
from __future__ import annotations

import gzip
import importlib.metadata as md
import json
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from ortak import ATLA, WIN, Hata, bilgi, calis, gerekli, program, venv_python

try:
    from packaging.requirements import InvalidRequirement, Requirement
    from packaging.specifiers import SpecifierSet
    from packaging.version import InvalidVersion, Version
except ImportError:
    from pip._vendor.packaging.requirements import InvalidRequirement, Requirement
    from pip._vendor.packaging.specifiers import SpecifierSet
    from pip._vendor.packaging.version import InvalidVersion, Version

AD = {"pip": re.compile(r"^[A-Za-z0-9]([A-Za-z0-9._-]{0,98}[A-Za-z0-9])?$"),
      "npm": re.compile(r"^(@[a-z0-9~-][a-z0-9._~-]*/)?[a-zA-Z0-9~-][a-zA-Z0-9._~-]{0,120}$"),
      "nuget": re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,99}$")}
SURUM = re.compile(r"^[0-9][0-9A-Za-z.+!-]{0,60}$")
KILIT = "requirements.lock.txt"
ONEM = ["belirtilmemiş", "düşük", "orta", "yüksek", "kritik"]
ONEM_EN = {"low": 1, "moderate": 2, "medium": 2, "high": 3, "critical": 4}


def pep503(ad: str) -> str:
    return re.sub(r"[-_.]+", "-", ad).lower()


# ------------------------------------------------------------------ sürüm karşılaştırma
def semver(s: str) -> tuple:
    """npm ve NuGet sürümleri için sıralama anahtarı (NuGet'in 4 parçalı sürümleri dahil)."""
    m = re.match(r"^[v=\s]*(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?(?:\+.*)?$", s.strip())
    if not m:
        raise ValueError(s)
    on = tuple((0, int(x), "") if x.isdigit() else (1, 0, x.lower()) for x in m[5].split(".")) if m[5] else ()
    return tuple(int(x or 0) for x in m.groups()[:4]), 0 if on else 1, on


def anahtar(eko: str, s: str):
    return Version(s) if eko == "pip" else semver(s)


def kararli(eko: str, s: str) -> bool:
    try:
        return not Version(s).is_prerelease if eko == "pip" else semver(s)[1] == 1
    except (InvalidVersion, ValueError):
        return False


def ana(eko: str, s: str) -> int:
    return Version(s).major if eko == "pip" else semver(s)[0][0]


def buyuk_mu(eko: str, eski: str, yeni: str) -> bool:
    return ana(eko, eski) != ana(eko, yeni)


def npm_aralik(surum: str, aralik: str) -> bool:
    """Bildirimlerde kullanılan biçim: karşılaştırmalar, boşluk 've', || 'veya'."""
    v = semver(surum)
    for kisim in aralik.split("||"):
        kosul = re.findall(r"(<=|>=|<|>|=)?\s*(\*|v?\d[^\s,]*)", kisim)
        if not kosul:
            continue
        tamam = True
        for op, d in kosul:
            if d == "*":
                continue
            h = semver(d)
            tamam &= {"<": v < h, "<=": v <= h, ">": v > h, ">=": v >= h}.get(op, v == h)
        if tamam:
            return True
    return False


def nuget_aralik(surum: str, aralik: str) -> bool:
    v, a = semver(surum), aralik.strip()
    if a[0] not in "[(":
        return v >= semver(a)
    ic = [x.strip() for x in a[1:-1].split(",")]
    if len(ic) == 1:
        return v == semver(ic[0])
    return (not ic[0] or (v >= semver(ic[0]) if a[0] == "[" else v > semver(ic[0]))) and \
           (not ic[1] or (v <= semver(ic[1]) if a[-1] == "]" else v < semver(ic[1])))


# ------------------------------------------------------------------ ağ
def getir(adres: str, veri=None, basliklar: dict | None = None):
    """JSON getirir. 404 için None; diğer sorunlarda Hata."""
    b = {"User-Agent": "paket-denetimi/1.0", "Accept-Encoding": "gzip", **(basliklar or {})}
    if veri is not None:
        veri, b["Content-Type"] = json.dumps(veri).encode(), "application/json"
    sunucu = adres.split("/")[2]
    for deneme in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(adres, veri, b), timeout=30) as y:
                g = y.read()
            return json.loads(gzip.decompress(g) if g[:2] == b"\x1f\x8b" else g)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code not in (429, 500, 502, 503, 504) or deneme == 2:
                raise Hata(f"{sunucu} {e.code} döndürdü") from None
        except (OSError, ValueError) as e:
            if deneme == 2:
                raise Hata(f"{sunucu} adresine ulaşılamadı: {getattr(e, 'reason', e)}") from None
        time.sleep(1.5 * (deneme + 1))


# ------------------------------------------------------------------ projedeki paketler
def _dosyalar(p: Path, derin: int = 3):
    yigin = [(p, 0)]
    while yigin:
        d, s = yigin.pop()
        for x in sorted(d.iterdir()):
            if x.is_dir() and not x.is_symlink():
                if s < derin and x.name not in ATLA and not x.name.startswith("."):
                    yigin.append((x, s + 1))
            elif x.is_file():
                yield x


def bul(p: Path) -> dict:
    """{'pip': [dosyalar], 'npm': [package.json], 'nuget': [csproj, props]}"""
    out = {"pip": [], "npm": [], "nuget": []}
    for f in _dosyalar(p):
        a = f.name.lower()
        if (re.match(r"^requirements[\w.-]*\.txt$", a) and a != KILIT) or (a == "pyproject.toml" and _pyproject(f)):
            out["pip"].append(f)
        elif a == "package.json":
            out["npm"].append(f)
        elif a.endswith((".csproj", ".vbproj", ".fsproj")) or a in ("directory.packages.props", "packages.config"):
            out["nuget"].append(f)
    return {k: v for k, v in out.items() if v}


def _pyproject(f: Path) -> list[str]:
    try:
        t = tomllib.loads(f.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return []
    pr = t.get("project") or {}
    return [x for l in [pr.get("dependencies") or [], *(pr.get("optional-dependencies") or {}).values()] for x in l if isinstance(x, str)]


def gereksinim(satir: str) -> Requirement | None:
    s = re.split(r"\s#|^#|\s--", satir.strip())[0].strip().rstrip("\\").strip()
    if not s or s.startswith("-"):
        return None
    try:
        return Requirement(s)
    except InvalidRequirement:
        return None


def pip_dogrudan(dosyalar: list[Path]) -> dict[str, tuple[Requirement, Path]]:
    out = {}
    for f in dosyalar:
        for s in _pyproject(f) if f.name.lower() == "pyproject.toml" else f.read_text(encoding="utf-8-sig").splitlines():
            r = gereksinim(s)
            if r:
                out.setdefault(pep503(r.name), (r, f))
    return out


def site_packages(p: Path) -> Path | None:
    py = venv_python(p)
    if not py:
        return None
    k = py.parent.parent
    return next(iter([k / "Lib/site-packages"] if WIN else sorted(k.glob("lib/python3*/site-packages"))), None)


def paketler(p: Path) -> tuple[list[dict], list[str]]:
    """Projedeki paketler: eko, ad, surum, dogrudan, dosya. İkinci değer kullanıcıya söylenecek notlar."""
    out, not_ = [], []
    b = bul(p)
    if "pip" in b:
        dg = pip_dogrudan(b["pip"])
        sp = site_packages(p)
        if sp:
            for d in md.distributions(path=[str(sp)]):
                ad = pep503(d.metadata["Name"] or "")
                if not ad or (ad in ("pip", "setuptools", "wheel") and ad not in dg):
                    continue
                if (d.read_text("direct_url.json") or "").strip():
                    not_.append(f"{ad}: PyPI dışından kurulmuş, denetlenmedi")
                    continue
                out.append(dict(eko="pip", ad=ad, surum=d.version, dogrudan=ad in dg, dosya=str(dg[ad][1]) if ad in dg else ""))
            kurulu = {x["ad"] for x in out}
            for ad, (r, f) in dg.items():
                if ad not in kurulu and (r.marker is None or r.marker.evaluate({"extra": ""})):
                    not_.append(f"{ad}: {f.name} içinde yazıyor ama kurulu değil")
        else:
            not_.append("Python sanal ortamı (.venv) yok; yalnızca dosyada == ile sabitlenen sürümler denetlendi")
            for ad, (r, f) in dg.items():
                s = [x.version for x in r.specifier if x.operator == "==" and "*" not in x.version]
                if s:
                    out.append(dict(eko="pip", ad=ad, surum=s[0], dogrudan=True, dosya=str(f)))
                else:
                    not_.append(f"{ad}: sürümü sabitlenmemiş, denetlenemedi")
    for f in b.get("npm", []):
        j = json.loads(f.read_text(encoding="utf-8-sig"))
        dg = {**(j.get("dependencies") or {}), **(j.get("devDependencies") or {})}
        kilit = f.parent / "package-lock.json"
        if not kilit.is_file():
            if dg:
                not_.append(f"{f.relative_to(p)}: package-lock.json yok" + (", yarn/pnpm projeleri denetlenemiyor" if any((f.parent / x).exists() for x in ("yarn.lock", "pnpm-lock.yaml")) else "; npm install ile oluşturulmalı"))
            continue
        gor = set()
        for yol, x in (json.loads(kilit.read_text(encoding="utf-8")).get("packages") or {}).items():
            if "node_modules/" not in yol or x.get("link") or not x.get("version"):
                continue
            ad = x.get("name") or yol.rsplit("node_modules/", 1)[1]
            if x.get("resolved") and not x["resolved"].startswith("https://registry.npmjs.org/"):
                not_.append(f"{ad}: npmjs.org dışından kurulmuş, denetlenmedi")
                continue
            dog = yol == "node_modules/" + ad and ad in dg
            if (ad, x["version"]) in gor and not dog:
                continue
            gor.add((ad, x["version"]))
            out.append(dict(eko="npm", ad=ad, surum=x["version"], dogrudan=dog, dosya=str(f), gelistirme=bool(x.get("dev"))))
    for f in b.get("nuget", []):
        if f.name.lower() == "directory.packages.props":
            continue
        kok = ET.fromstring(f.read_text(encoding="utf-8-sig"))
        if f.name.lower() == "packages.config":
            not_.append(f"{f.relative_to(p)}: eski biçim; paketleri gösterilir ama buradan güncellenemez")
            out += [dict(eko="nuget", ad=x.get("id"), surum=x.get("version"), dogrudan=True, dosya=str(f)) for x in kok.iter("package")]
            continue
        dg = {x.get("Include", "").lower() for x in kok.iter() if x.tag.endswith("PackageReference")}
        assets = f.parent / "obj/project.assets.json"
        if not assets.is_file() or assets.stat().st_mtime < f.stat().st_mtime:
            if program("dotnet"):
                kod, o = calis([gerekli("dotnet"), "restore", f, "--nologo", "-v", "q"], f.parent, hata_ver=False)
                if kod:
                    not_.append(f"{f.name}: dotnet restore başarısız, sonuç eksik olabilir. {o.strip()[-300:]}")
            else:
                not_.append(f".NET SDK yok; {f.name} için dolaylı paketler görülemedi")
        if assets.is_file():
            for ad_s, x in json.loads(assets.read_text(encoding="utf-8-sig")).get("libraries", {}).items():
                if x.get("type") == "package":
                    ad, s = ad_s.rsplit("/", 1)
                    out.append(dict(eko="nuget", ad=ad, surum=s, dogrudan=ad.lower() in dg, dosya=str(f)))
        else:
            for x in kok.iter():
                s = x.get("Version") or x.findtext("{*}Version") or ""
                if x.tag.endswith("PackageReference") and SURUM.match(s):
                    out.append(dict(eko="nuget", ad=x.get("Include"), surum=s, dogrudan=True, dosya=str(f)))
    for x in out:
        x["proje"] = Path(x["dosya"]).name if x["dosya"] else ""
    return out, not_


# ------------------------------------------------------------------ kayıt sorguları
_bellek: dict = {}


def _bir(anah, fn):
    if anah not in _bellek:
        _bellek[anah] = fn()
    return _bellek[anah]


def surumler(eko: str, ad: str, py: str = "") -> list[str]:
    """Yayından çekilmemiş kararlı sürümler, küçükten büyüğe. Paket yoksa boş liste."""
    def oku():
        if eko == "pip":
            j = getir(f"https://pypi.org/pypi/{quote(ad)}/json")
            if not j:
                return []
            uy = lambda ds: any(not d.get("yanked") and (not py or not d.get("requires_python") or _py_uyar(d["requires_python"], py)) for d in ds)
            out = [s for s, ds in j["releases"].items() if uy(ds)]
        elif eko == "npm":
            j = getir(f"https://registry.npmjs.org/{quote(ad, safe='@')}", basliklar={"Accept": "application/vnd.npm.install-v1+json"})
            if not j:
                return []
            son = (j.get("dist-tags") or {}).get("latest")
            out = [s for s, x in j["versions"].items() if not x.get("deprecated") or s == son]
            if son and kararli(eko, son):     # "latest" etiketinin üstü yazarın henüz önermediği sürümdür
                out = [s for s in out if kararli(eko, s) and semver(s) <= semver(son)]
        else:
            j = getir(f"https://api.nuget.org/v3-flatcontainer/{quote(ad.lower())}/index.json")
            out = (j or {}).get("versions", [])
        return sorted((s for s in out if kararli(eko, s)), key=lambda s: anahtar(eko, s))
    return _bir((eko, ad.lower(), py), oku)


def _py_uyar(kosul: str, py: str) -> bool:
    try:
        return SpecifierSet(kosul).contains(py, prereleases=True)
    except ValueError:
        return True


def _nuget_listeli(ad: str, s: str) -> bool:
    j = _bir(("liste", ad.lower(), s), lambda: getir(f"https://api.nuget.org/v3/registration5-gz-semver2/{quote(ad.lower())}/{s.lower()}.json"))
    return bool(j) and j.get("listed", True)


def en_yeni(eko: str, ad: str, py: str = "", ana_surum: int | None = None, alt: str = "", ara: str = "") -> str:
    """En yeni kararlı sürüm; ana_surum verilirse o ana sürüm, ara verilirse aynı x.y içinde."""
    for s in reversed(surumler(eko, ad, py)):
        if alt and anahtar(eko, s) <= anahtar(eko, alt):
            break
        if ara and re.findall(r"\d+", s)[:2] != re.findall(r"\d+", ara)[:2]:
            continue
        if (ana_surum is None or ana(eko, s) == ana_surum) and (eko != "nuget" or _nuget_listeli(ad, s)):
            return s
    return ""


def _nuget_acik() -> dict:
    def oku():
        out: dict = {}
        for x in getir("https://api.nuget.org/v3/vulnerabilities/index.json") or []:
            for ad, l in (getir(x["@id"]) or {}).items():
                out.setdefault(ad.lower(), []).extend(l)
        if not out:
            raise Hata("NuGet güvenlik listesi boş geldi")
        return out
    return _bir("nuget-acik", oku)


def _pip_acik(ad: str, s: str) -> list[dict]:
    def oku():
        j = getir(f"https://pypi.org/pypi/{quote(ad)}/{quote(s)}/json")
        if j is None:
            raise Hata(f"{ad} {s} PyPI'de yok")
        grup: list[dict] = []
        for v in j.get("vulnerabilities") or []:
            if v.get("withdrawn"):
                continue
            kim = {v["id"], *(v.get("aliases") or [])}
            g = next((g for g in grup if g["kim"] & kim), None)
            if not g:
                grup.append(g := {"kim": set(), "duz": [], "ozet": "", "url": v.get("link") or ""})
            g["kim"] |= kim
            g["duz"] += v.get("fixed_in") or []
            g["ozet"] = g["ozet"] or v.get("summary") or (v.get("details") or "").strip().split("\n")[0][:160]
        out = []
        for g in grup:
            ghsa = next((k for k in sorted(g["kim"]) if k.startswith("GHSA-")), "")
            cve = next((k for k in sorted(g["kim"]) if k.startswith("CVE-")), "")
            onem = 0
            if ghsa:                       # PyPI önem derecesi vermez; OSV'nin resmi veri deposunda vardır
                try:
                    o = getir(f"https://osv-vulnerabilities.storage.googleapis.com/PyPI/{ghsa}.json") or {}
                    onem = ONEM_EN.get(str((o.get("database_specific") or {}).get("severity", "")).lower(), 0)
                    g["ozet"] = o.get("summary") or g["ozet"]
                except Hata:
                    pass
            out.append({"no": cve or ghsa or sorted(g["kim"])[0], "onem": onem, "ozet": g["ozet"],
                        "url": f"https://github.com/advisories/{ghsa}" if ghsa else g["url"]})
        return out
    return _bir(("pip-acik", ad, s), oku)


def _npm_acik(istek: dict[str, set]) -> dict[str, list]:
    out: dict = {}
    adlar = sorted(istek)
    for i in range(0, len(adlar), 400):
        out |= getir("https://registry.npmjs.org/-/npm/v1/security/advisories/bulk", {a: sorted(istek[a]) for a in adlar[i:i + 400]}) or {}
    return out


def aciklar(eko: str, liste: list[tuple[str, str]]) -> tuple[dict, dict]:
    """({(ad, sürüm): [açık]}, {(ad, sürüm): hata}). Sorgulanamayan paket 'temiz' sayılmaz."""
    sonuc, hata = {}, {}
    liste = sorted(set(liste))
    if not liste:
        return sonuc, hata
    if eko == "pip":
        def bir(x):
            try:
                sonuc[x] = _pip_acik(*x)
            except Hata as e:
                hata[x] = str(e)
        with ThreadPoolExecutor(8) as h:
            list(h.map(bir, liste))
        return sonuc, hata
    try:
        if eko == "npm":
            istek: dict = {}
            for a, s in liste:
                istek.setdefault(a, set()).add(s)
            kay = _npm_acik(istek)
        else:
            kay = _nuget_acik()
    except Hata as e:
        return sonuc, {x: str(e) for x in liste}
    for a, s in liste:
        l = []
        for v in kay.get(a if eko == "npm" else a.lower(), []):
            try:
                uyar = npm_aralik(s, v["vulnerable_versions"]) if eko == "npm" else nuget_aralik(s, v["versions"])
            except (ValueError, IndexError):
                uyar = True               # aralık okunamadıysa güvenli tarafta kal
            if uyar:
                l.append({"no": v["url"].rsplit("/", 1)[-1], "onem": ONEM_EN.get(v["severity"], 0) if eko == "npm" else int(v["severity"]) + 1,
                          "ozet": v.get("title", ""), "url": v["url"]})
        sonuc[(a, s)] = l
    return sonuc, hata


def ilk_yayin(eko: str, ad: str) -> str:
    """Paketin ilk yayımlandığı gün (YYYY-AA-GG)."""
    if eko == "pip":
        j = getir(f"https://pypi.org/pypi/{quote(ad)}/json") or {}
        return min((d["upload_time"][:10] for ds in j.get("releases", {}).values() for d in ds), default="")
    if eko == "npm":
        return ((getir(f"https://registry.npmjs.org/{quote(ad, safe='@')}") or {}).get("time") or {}).get("created", "")[:10]
    j = getir(f"https://api.nuget.org/v3-flatcontainer/{quote(ad.lower())}/index.json") or {}
    gun = [(getir(f"https://api.nuget.org/v3/registration5-gz-semver2/{quote(ad.lower())}/{s.lower()}.json") or {}).get("published", "")[:10]
           for s in j.get("versions", [])[:3]]
    return min((g for g in gun if g > "1901"), default="")   # listeden kaldırılan sürümlerin tarihi 1900 görünür


# ------------------------------------------------------------------ venv
def venv_kur(p: Path) -> None:
    calis([sys.executable, "-I", "-m", "venv", *(["--clear"] if (p / ".venv").exists() else []), p / ".venv"], p)


def pip(p: Path, *a, **k) -> tuple[int, str]:
    return calis([venv_python(p), "-I", "-m", "pip", "--disable-pip-version-check", "--no-input", *a], p, **k)


def donuk(p: Path) -> list[str]:
    return sorted((s for s in pip(p, "freeze", "--local")[1].splitlines() if gereksinim(s)), key=str.lower)


def kilit_yaz(p: Path) -> None:
    (p / KILIT).write_text("# Kurulu butun paketlerin tam surumleri. Kendiliginden yazilir, elle degistirmeyin.\n" + "\n".join(donuk(p)) + "\n", encoding="utf-8")


def pip_kur_ve_kilitle(p: Path, ilk: bool = False) -> None:
    r = p / "requirements.txt"
    pip(p, "install", "-r", r, *(["-c", p / KILIT] if (p / KILIT).exists() else []))
    if ilk:
        s = {pep503(gereksinim(x).name): gereksinim(x) for x in donuk(p)}
        r.write_text("\n".join(f"{x.strip()}{s[pep503(x.strip())].specifier}" for x in r.read_text().split()) + "\n", encoding="utf-8")
    kilit_yaz(p)
