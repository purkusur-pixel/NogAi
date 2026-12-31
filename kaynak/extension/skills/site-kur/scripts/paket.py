"""Paket güvenliği: denetim, onaylı güncelleme, geri alma."""
from __future__ import annotations

import datetime as dt

import html
import json
import re
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evren_sdk import cikti_yolu

import kitaplik as kt
from kitaplik import AD, KILIT, ONEM, SURUM, buyuk_mu, gereksinim, pep503
from ortak import KUNYE, Hata, agac_durdur, bilgi, bos_port, calis, gerekli, kunye_oku, ozel_klasor, program, proje_yolu, venv_python

EKO_AD = {"pip": "Python (PyPI)", "npm": "JavaScript (npm)", "nuget": ".NET (NuGet)"}


def _py_surum(p: Path) -> str:
    py = venv_python(p)
    return calis([py, "-I", "-c", "import platform;print(platform.python_version())"], p)[1].strip() if py else ""


# ------------------------------------------------------------------ denetim
def tara(p: Path) -> dict:
    liste, notlar = kt.paketler(p)
    if not liste and not notlar:
        raise Hata("Bu projede requirements.txt, pyproject.toml, package.json veya .csproj bulunamadı.")
    py = _py_surum(p)
    denetlenemedi: dict = {}
    bilgi(f"{len(liste)} paket denetleniyor")

    def sor(x):
        try:
            x["son"] = kt.en_yeni(x["eko"], x["ad"], py if x["eko"] == "pip" else "")
            if not x["son"]:
                denetlenemedi[f"{x['ad']} {x['surum']}"] = "genel kayıtta kararlı sürüm bulunamadı"
        except Hata as e:
            x["son"] = ""
            denetlenemedi[f"{x['ad']} {x['surum']}"] = str(e)
    with ThreadPoolExecutor(8) as h:
        list(h.map(sor, liste))

    for eko in {x["eko"] for x in liste}:
        ben = [x for x in liste if x["eko"] == eko]
        acik, hata = kt.aciklar(eko, [(x["ad"], x["surum"]) for x in ben])
        for x in ben:
            x["acik"] = sorted(acik.get((x["ad"], x["surum"]), []), key=lambda a: -a["onem"])
            if (x["ad"], x["surum"]) in hata:
                denetlenemedi[f"{x['ad']} {x['surum']}"] = hata[(x["ad"], x["surum"])]
        # Açığı olanlar için öneri: önce aynı ana sürümün en yenisi, o da açıksa en yeni sürüm.
        sorunlu = [x for x in ben if x["acik"]]
        aday = {}
        for x in sorunlu:
            pv = py if eko == "pip" else ""
            a = kt.en_yeni(eko, x["ad"], pv, ana_surum=kt.ana(eko, x["surum"]), alt=x["surum"])
            # 0.x sürümlerde ara sürüm de uyumu bozabilir; önce aynı 0.y içine bakılır.
            a0 = kt.en_yeni(eko, x["ad"], pv, alt=x["surum"], ara=x["surum"]) if kt.ana(eko, x["surum"]) == 0 else ""
            aday[id(x)] = list(dict.fromkeys(s for s in (a0, a, x["son"]) if s and kt.anahtar(eko, s) > kt.anahtar(eko, x["surum"])))
        ac2, ht2 = kt.aciklar(eko, [(x["ad"], s) for x in sorunlu for s in aday[id(x)]])
        for x in sorunlu:
            temiz = [s for s in aday[id(x)] if (x["ad"], s) not in ht2 and not ac2.get((x["ad"], s))]
            x["oneri"] = temiz[0] if temiz else ""
            ayni = [s for s in aday[id(x)] if not buyuk_mu(eko, x["surum"], s) and (x["ad"], s) not in ht2]
            if ayni and (not x["oneri"] or buyuk_mu(eko, x["surum"], x["oneri"])):
                x["ara"] = {"surum": ayni[-1], "kalan": len(ac2.get((x["ad"], ayni[-1]), []))}
    for x in liste:
        if not x["acik"]:
            x["oneri"] = x["son"] if x["dogrudan"] and _yeni_mi(x) else ""
        x["buyuk"] = bool(x["oneri"]) and buyuk_mu(x["eko"], x["surum"], x["oneri"])
        x["guncel_degil"] = _yeni_mi(x)
    liste.sort(key=lambda x: (-max([a["onem"] + 1 for a in x["acik"]], default=0), not x["dogrudan"], x["eko"], x["ad"].lower()))
    r = {"proje": p.name, "zaman": dt.datetime.now().isoformat(timespec="seconds"), "paketler": liste, "notlar": notlar, "denetlenemedi": denetlenemedi}
    (ozel_klasor(p) / "paket-raporu.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return r


def _yeni_mi(x) -> bool:
    try:
        return bool(x["son"]) and kt.anahtar(x["eko"], x["son"]) > kt.anahtar(x["eko"], x["surum"])
    except ValueError:
        return False


def _girdi(x) -> dict:
    return {"ekosistem": x["eko"], "ad": x["ad"], "eski": x["surum"], "yeni": x["oneri"], "buyuk_surum": x["buyuk"]}


def paket_tara(proje: str, bicim: str = "metin") -> str:
    """Projedeki paketlerin güvenlik açıklarını ve güncel sürümlerini gösterir."""
    p = proje_yolu(proje)
    r = tara(p)
    if bicim == "json":
        # Araç yanıtının boyu sınırlı olduğu için ayrıntı dosyadadır.
        return json.dumps({"dosya": str(p / ".evren" / "paket-raporu.json"), "paket": len(r["paketler"]), "acikli": sum(bool(x["acik"]) for x in r["paketler"]),
                           "eski": sum(x["guncel_degil"] and x["dogrudan"] for x in r["paketler"]), "denetlenemedi": len(r["denetlenemedi"])}, ensure_ascii=False)
    acikli = [x for x in r["paketler"] if x["acik"]]
    eski = [x for x in r["paketler"] if x["guncel_degil"] and not x["acik"] and x["dogrudan"]]
    s = [f"{len(r['paketler'])} paket denetlendi: {len(acikli)} pakette bilinen açık var, {len(eski)} doğrudan paketin yeni sürümü var."]
    if r["denetlenemedi"]:
        s.append(f"DİKKAT: {len(r['denetlenemedi'])} paket denetlenemedi, temiz sayılmaz: " + "; ".join(f"{k} ({v})" for k, v in list(r["denetlenemedi"].items())[:6]))
    if acikli:
        s.append("\nAçığı olanlar:")
        for x in acikli[:25]:
            s.append(f"- {x['ad']} {x['surum']} ({x['eko']}{'' if x['dogrudan'] else ', dolaylı'}) -> "
                     + (x["oneri"] + (" BÜYÜK SÜRÜM" if x["buyuk"] else "") if x["oneri"] else "açığı kapatan sürüm yok")
                     + (f"; ana sürümü değiştirmeden {x['ara']['surum']} ({len(x['acik'])} açıktan {x['ara']['kalan']} kalır)" if x.get("ara") else ""))
            s += [f"    {ONEM[a['onem']]}: {a['no']} {a['ozet'][:110]}" for a in x["acik"][:3]]
            if len(x["acik"]) > 3:
                s.append(f"    ve {len(x['acik']) - 3} açık daha (raporda)")
    if eski:
        s.append("\nYeni sürümü olanlar (bilinen açığı yok):")
        s += [f"- {x['ad']} {x['surum']} -> {x['oneri']}{' BÜYÜK SÜRÜM' if x['buyuk'] else ''}" for x in eski[:30]]
    s += ["\nNotlar:"] + ["- " + n for n in r["notlar"][:10]] if r["notlar"] else []
    if acikli:
        dog = [_girdi(x) for x in acikli if x["oneri"] and x["dogrudan"]]
        dol = [_girdi(x) for x in acikli if x["oneri"] and not x["dogrudan"] and not x["buyuk"]]
        if dog:
            s.append("\nÖnce doğrudan paketler (paket_guncelle girdisi; büyük sürümleri kullanıcıya ayrı sorun):\n" + json.dumps(dog[:20], ensure_ascii=False))
            if any(not x["dogrudan"] for x in acikli):
                s.append("Dolaylı paketlerin açığı çoğunlukla bununla kapanır. Ardından yeniden tarayın.")
        elif dol:
            s.append("\nDolaylı paketler (paket_guncelle girdisi):\n" + json.dumps(dol[:20], ensure_ascii=False))
        if not dog and any(x["buyuk"] or not x["oneri"] for x in acikli if not x["dogrudan"]):
            s.append("Büyük sürüm isteyen dolaylı paketi tek başına yükseltmek siteyi bozabilir; onu kullanan paketin yeni sürümünü beklemek veya değiştirmek gerekir.")
    h = cikti_yolu(f"{r['proje']}-paket-raporu", "html")
    h.write_text(rapor_html(r), encoding="utf-8")
    s.append(f"\nRapor: {h}")
    return "\n".join(s)


def rapor_html(r: dict) -> str:
    e = html.escape
    satir = []
    for x in r["paketler"]:
        en = max((a["onem"] for a in x["acik"]), default=-1)
        li = [f'<li><a href="{e(a["url"], True)}" rel="noreferrer">{e(a["no"])}</a> <b>{ONEM[a["onem"]]}</b> {e(a["ozet"])}</li>' if a["url"].startswith("https://")
              else f'<li>{e(a["no"])} <b>{ONEM[a["onem"]]}</b> {e(a["ozet"])}</li>' for a in x["acik"]]
        ac = "<ul>" + "".join(li[:3]) + "</ul>" + (f"<details><summary>{len(li) - 3} açık daha</summary><ul>{''.join(li[3:])}</ul></details>" if len(li) > 3 else "") if li else ""
        dm = f"{x['ad']} {x['surum']}" in r["denetlenemedi"]
        satir.append(f'<tr class="{"o" + str(en) if en >= 0 else ""}"><td><b>{e(x["ad"])}</b><small>{EKO_AD[x["eko"]]}{"" if x["dogrudan"] else ", dolaylı"}</small></td>'
                     f'<td>{e(x["surum"])}</td><td>{e(x["son"]) or "bilinmiyor"}</td><td>{e(x["oneri"])}{"<small>büyük sürüm</small>" if x["buyuk"] else ""}{"<small>aynı ana sürümde " + e(x["ara"]["surum"]) + ", " + str(x["ara"]["kalan"]) + " açık kalır</small>" if x.get("ara") else ""}</td>'
                     f'<td>{ac if ac else "denetlenemedi" if dm else "bilinen açık yok"}</td></tr>')
    n = sum(bool(x["acik"]) for x in r["paketler"])
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Paket raporu: {e(r['proje'])}</title>
<style>body{{font:15px/1.5 "Segoe UI",system-ui,sans-serif;margin:2rem auto;padding:0 1rem;max-width:75rem;color:#1d2523;background:#fff}}h1{{margin:0}}
.k{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;margin-top:1.5rem}}th,td{{text-align:left;vertical-align:top;padding:.55rem .7rem;border-bottom:1px solid #ddd}}
small{{display:block;color:#5b6764}}ul{{margin:0;padding-left:1.1rem}}.o4 td:first-child,.o3 td:first-child{{box-shadow:inset 4px 0 #b3261e}}.o2 td:first-child{{box-shadow:inset 4px 0 #c77700}}.o0 td:first-child,.o1 td:first-child{{box-shadow:inset 4px 0 #8a8a8a}}</style>
<h1>{e(r['proje'])} paket raporu</h1><p>{e(r['zaman'].replace('T', ' '))}. {len(r['paketler'])} paketin {n} tanesinde bilinen açık var{f", {len(r['denetlenemedi'])} paket denetlenemedi" if r['denetlenemedi'] else ""}.</p>
<div class="k"><table><thead><tr><th>Paket<th>Kurulu<th>En yeni<th>Öneri<th>Güvenlik</tr></thead><tbody>{''.join(satir)}</tbody></table></div>
{'<h2>Notlar</h2><ul>' + ''.join(f'<li>{e(x)}</li>' for x in r['notlar']) + '</ul>' if r['notlar'] else ''}</html>"""


# ------------------------------------------------------------------ yedek
def _paket_dosyalari(p: Path) -> list[Path]:
    b = kt.bul(p)
    l = [f for v in b.values() for f in v]
    l += [f.parent / "package-lock.json" for f in b.get("npm", [])] + [f.parent / "packages.lock.json" for f in b.get("nuget", [])]
    if "pip" in b:
        l.append(p / KILIT)
    return sorted(set(l))


def _yedekle(p: Path, neden: str) -> Path:
    y = ozel_klasor(p) / "yedek" / dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]
    y.mkdir(parents=True)
    kayit = {"neden": neden, "zaman": dt.datetime.now().isoformat(timespec="seconds"), "dosyalar": {}}
    for f in _paket_dosyalari(p):
        g = f.relative_to(p).as_posix()
        kayit["dosyalar"][g] = f.is_file()
        if f.is_file():
            (y / "d" / g).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, y / "d" / g)
    if venv_python(p) and "pip" in kt.bul(p):
        kayit["pip"] = kt.donuk(p)
    (y / "kayit.json").write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
    return y


def _geri_yukle(p: Path, y: Path) -> None:
    kayit = json.loads((y / "kayit.json").read_text(encoding="utf-8"))
    for g, vardi in kayit["dosyalar"].items():
        h = (p / g).resolve()
        if p not in h.parents:
            raise Hata("Yedek kaydı bozuk.")
        if vardi:
            shutil.copyfile(y / "d" / g, h)
        else:
            h.unlink(missing_ok=True)
    if "pip" in kayit and venv_python(p):
        simdi = {pep503(gereksinim(s).name) for s in kt.donuk(p)}
        once = {pep503(gereksinim(s).name) for s in kayit["pip"]}
        if simdi - once:
            kt.pip(p, "uninstall", "-y", *sorted(simdi - once))
        if kayit["pip"]:
            with tempfile.TemporaryDirectory() as g:
                (Path(g) / "r.txt").write_text("\n".join(kayit["pip"]), encoding="utf-8")
                kt.pip(p, "install", "--no-deps", "-r", Path(g) / "r.txt")
    for g, vardi in kayit["dosyalar"].items():
        f = p / g
        if g.endswith("package-lock.json") and f.with_name("package.json").is_file():
            calis([gerekli("npm"), "ci" if vardi else "install", "--no-audit", *([] if vardi else ["--no-package-lock"])], f.parent)
        elif g.lower().endswith("proj") and program("dotnet"):
            calis([gerekli("dotnet"), "restore", f, "--nologo", "-v", "q"], f.parent)


# ------------------------------------------------------------------ dosya düzenleme
def _oku(f: Path) -> tuple[str, str]:
    ham = f.read_bytes()
    kod = "utf-8-sig" if ham.startswith(b"\xef\xbb\xbf") else "utf-8"
    return ham.decode(kod), kod


def _yaz(f: Path, t: str, kod: str) -> None:
    f.write_bytes(t.encode(kod))      # satır sonları olduğu gibi kalır


def _satir_ekle(t: str, satir: str) -> str:
    nl = "\r\n" if "\r\n" in t else "\n"
    return t + (nl if t.strip() and not t.endswith("\n") else "") + satir + nl


def _pip_yaz(f: Path, ad: str, yeni: str) -> bool:
    t, kod = _oku(f)
    def cevir(r) -> str:
        return r.name + (f"[{','.join(sorted(r.extras))}]" if r.extras else "") + f"=={yeni}" + (f" ; {r.marker}" if r.marker else "")
    if f.name.lower() == "pyproject.toml":
        for d in kt._pyproject(f):
            r = gereksinim(d)
            if r and pep503(r.name) == ad:
                y = cevir(r)
                for t1 in ('"', "'"):
                    if t1 + d + t1 in t and t1 not in y:
                        _yaz(f, t.replace(t1 + d + t1, t1 + y + t1), kod)
                        return True
        return False
    out, oldu = [], False
    for s in t.splitlines(keepends=True):
        r = gereksinim(s)
        if r and pep503(r.name) == ad:
            if "--hash" in s or s.rstrip().endswith("\\"):
                raise Hata(f"{f.name} paket özetleri (--hash) içeriyor; pip-compile gibi kendi aracıyla güncelleyin.")
            son = re.search(r"\r?\n?$", s)[0]
            yor = re.search(r"\s+#.*", s.rstrip("\r\n"))
            s, oldu = cevir(r) + (yor[0] if yor else "") + son, True
        out.append(s)
    if oldu:
        _yaz(f, "".join(out), kod)
    return oldu


def _nuget_yaz(f: Path, ad: str, yeni: str, dogrudan: bool) -> None:
    kok, merkez = f.parent, None
    while merkez is None:
        if (kok / "Directory.Packages.props").is_file():
            merkez = kok / "Directory.Packages.props"
        if (kok / ".evren").is_dir() or kok == kok.parent:
            break
        kok = kok.parent
    hedef, etiket = (merkez, "PackageVersion") if merkez else (f, "PackageReference")
    t, kod = _oku(hedef)
    a = re.escape(ad)
    for d in (rf'(<{etiket}\b[^>]*\bInclude="{a}"[^>]*\bVersion=")[^"]*(")', rf'(<{etiket}\b[^>]*\bVersion=")[^"]*("[^>]*\bInclude="{a}")',
              rf'(<{etiket}\b[^>]*\bInclude="{a}"[^>]*>\s*<Version>)[^<]*(</Version>)'):
        t2, n = re.subn(d, lambda m: m[1] + yeni + m[2], t, flags=re.I)
        if n:
            return _yaz(hedef, t2, kod)
    if dogrudan:
        raise Hata(f"{hedef.name} içinde {ad} sürümü bulunamadı (değişkenle verilmiş olabilir). Elle güncelleyin.")
    # Dolaylı paket: NuGet'in önerdiği yol, güvenli sürümü doğrudan başvuru olarak yazmaktır.
    ekle = [(merkez, f'    <PackageVersion Include="{ad}" Version="{yeni}" />'), (f, f'    <PackageReference Include="{ad}" />')] if merkez else \
        [(f, f'    <PackageReference Include="{ad}" Version="{yeni}" />')]
    for h, s in ekle:
        t, kod = _oku(h)
        nl = "\r\n" if "\r\n" in t else "\n"
        i = t.rindex("</Project>")
        _yaz(h, t[:i] + f"  <ItemGroup>{nl}{s}{nl}  </ItemGroup>{nl}" + t[i:], kod)


def _npm_overrides(f: Path, degis: dict | None) -> None:
    t, kod = _oku(f)
    j = json.loads(t)
    o = {**(j.get("overrides") or {}), **degis} if degis is not None else None
    if o is not None:
        j["overrides"] = o
    gir = re.search(r'\n([ \t]+)"', t)
    _yaz(f, json.dumps(j, ensure_ascii=False, indent=gir[1] if gir else 2) + "\n", kod)


# ------------------------------------------------------------------ güncelleme
def _uygula(p: Path, isler: list[dict]) -> None:
    pipler = [i for i in isler if i["eko"] == "pip"]
    if pipler:
        b = kt.bul(p)["pip"]
        kilitli, ek = (p / KILIT).is_file(), []
        for i in pipler:
            yazildi = [_pip_yaz(f, i["ad"], i["yeni"]) for f in b]
            if not any(yazildi):
                ek.append(f"{i['ad']}=={i['yeni']}")
                r = p / "requirements.txt"
                if not kilitli:
                    t, kod = _oku(r) if r.is_file() else ("", "utf-8")
                    _yaz(r, _satir_ekle(t, f"{i['ad']}=={i['yeni']}  # dolayli paket, guvenlik icin sabitlendi"), kod)
        if venv_python(p):
            hepsi = [f"{r.name}{'[' + ','.join(sorted(r.extras)) + ']' if r.extras else ''}{r.specifier}{' ; ' + str(r.marker) if r.marker else ''}"
                     for r, _ in kt.pip_dogrudan(b).values() if not r.url]
            with tempfile.TemporaryDirectory() as g:
                (Path(g) / "r.txt").write_text("\n".join(dict.fromkeys(hepsi + ek)), encoding="utf-8")
                kt.pip(p, "install", "-r", Path(g) / "r.txt")
            kt.pip(p, "check")
            if kilitli:
                kt.kilit_yaz(p)
    for f in sorted({i["dosya"] for i in isler if i["eko"] == "npm"}):
        f, ben = Path(f), [i for i in isler if i["eko"] == "npm" and i["dosya"] == str(f)]
        npm, j = gerekli("npm"), json.loads(_oku(Path(f))[0])
        for gel in (False, True):
            l = [f"{i['ad']}@{i['yeni']}" for i in ben if i["dogrudan"] and (i["ad"] in (j.get("devDependencies") or {})) == gel]
            if l:
                calis([npm, "install", "--no-audit", "--save-dev" if gel else "--save", *l], f.parent)
        dolayli = {i["ad"]: i["yeni"] for i in ben if not i["dogrudan"]}
        if dolayli:
            once = _oku(f)
            _npm_overrides(f, dolayli)
            calis([npm, "install", "--no-audit"], f.parent)
            # Bağımlılık aralığı izin veriyorsa kalıcı "overrides" gerekmez: kaldırıp sürümün korunduğuna bak.
            sonra = _oku(f)
            _yaz(f, *once)
            calis([npm, "install", "--no-audit"], f.parent)
            if any(x["ad"] in dolayli and x["surum"] != dolayli[x["ad"]] for x in kt.paketler(p)[0] if x["eko"] == "npm" and x["dosya"] == str(f)):
                _yaz(f, *sonra)
                calis([npm, "install", "--no-audit"], f.parent)
    nuget = [i for i in isler if i["eko"] == "nuget"]
    for i in nuget:
        _nuget_yaz(Path(i["dosya"]), i["ad"], i["yeni"], i["dogrudan"])
    for f in sorted({i["dosya"] for i in nuget}):
        if program("dotnet"):
            calis([gerekli("dotnet"), "build", f, "--nologo", "-v", "q"], Path(f).parent)


def _deneme(p: Path) -> str | None:
    """Siteyi boş bir portta kısa süre açar. '' sağlam, metin sorun, None denenemedi."""
    if not (p / KUNYE).is_file():
        return None
    import kur
    try:
        k = kunye_oku(p)
        if k["teknoloji"] == "django":
            calis([venv_python(p), "manage.py", "check"], p)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as g:
            s = kur.ac(p, k, bos_port(20000), gunluk=Path(g) / "g.log")
            agac_durdur(s["pid"])
        return "" if s["durum"] < 500 else f"ana sayfa {s['durum']} döndürüyor"
    except Hata as e:
        return str(e)


def _kisa(e: BaseException) -> str:
    s = str(e)
    return s if len(s) < 1200 else s[:300] + "\n...\n" + s[-800:]


def _durdur(p: Path) -> dict | None:
    import kur
    c = kur._calisan(p)
    if c:
        kur.site_durdur(str(p))
    return c


def _yeniden(p: Path, c: dict | None) -> str:
    if not c:
        return ""
    import kur
    try:
        return "\n" + kur._baslat(p, kunye_oku(p), c.get("ag", False))
    except Hata as e:
        return f"\nSite yeniden açılamadı: {e}"


def paket_guncelle(proje: str, paketler: list) -> str:
    """Seçilen paketleri verilen sürümlere günceller. Önce yedek alır, sorun çıkarsa kendisi geri döner."""
    p = proje_yolu(proje)
    if not isinstance(paketler, list) or not paketler:
        raise Hata("Güncellenecek paket listesi boş.")
    kurulu = kt.paketler(p)[0]
    isler = []
    for g in paketler:
        eko, ad, eski, yeni = (str(g.get(x) or "").strip() for x in ("ekosistem", "ad", "eski", "yeni"))
        if eko not in AD or not AD[eko].match(ad) or not SURUM.match(yeni):
            raise Hata(f"Geçersiz girdi: {g}. Alanlar: ekosistem (pip, npm, nuget), ad, eski, yeni, buyuk_surum.")
        es = lambda x: pep503(x) if eko == "pip" else x.lower() if eko == "nuget" else x
        ben = [x for x in kurulu if x["eko"] == eko and es(x["ad"]) == es(ad)]
        if not ben:
            raise Hata(f"{ad} bu projede kurulu değil. Yeni paket için paket_ekle kullanın.")
        x = [x for x in ben if x["surum"] == eski]
        if not x:
            raise Hata(f"{ad} için kurulu sürüm {ben[0]['surum']}; girdide {eski or 'boş'} yazıyor. paket_tara ile yeniden bakın.")
        if kt.anahtar(eko, yeni) <= kt.anahtar(eko, eski):
            raise Hata(f"{ad} {yeni}, kurulu {eski} sürümünden yeni değil. Eski sürüme dönmek için paket_geri_al.")
        if buyuk_mu(eko, eski, yeni) != bool(g.get("buyuk_surum")):
            raise Hata(f"{ad} {eski} -> {yeni} için buyuk_surum {str(buyuk_mu(eko, eski, yeni)).lower()} olmalı; kullanıcı onay ekranında bunu görür.")
        if yeni not in kt.surumler(eko, ad):
            raise Hata(f"{ad} {yeni} yayında yok, çekilmiş veya kararlı değil.")
        if any(a["dosya"].lower().endswith("packages.config") for a in x):
            raise Hata(f"{ad} eski packages.config biçiminde; Visual Studio'daki NuGet ekranından güncelleyin.")
        isler += [{**a, "yeni": yeni} for a in x]

    once = _deneme(p)
    c = _durdur(p)
    y = _yedekle(p, "güncelleme: " + ", ".join(f"{i['ad']} {i['surum']} -> {i['yeni']}" for i in isler))
    try:
        _uygula(p, isler)
        simdi = kt.paketler(p)[0]
        for i in isler:
            v = {x["surum"] for x in simdi if x["eko"] == i["eko"] and x["ad"].lower() == i["ad"].lower() and x["dosya"] in (i["dosya"], "")}
            if v and i["yeni"] not in v:
                raise Hata(f"{i['ad']} {i['yeni']} yerine {', '.join(sorted(v))} kuruldu; başka bir paket bu sürüme izin vermiyor.")
        sonra = _deneme(p)
        if sonra and not once:
            raise Hata(f"Site güncellemeden sonra açılmadı: {sonra}")
    except BaseException as e:
        try:
            _geri_yukle(p, y)
            shutil.rmtree(y)             # başarısız deneme geri alınacak bir güncelleme sayılmaz
        except Hata as e2:
            raise Hata(f"Güncelleme başarısız ({e}). Geri dönüş de tamamlanamadı: {e2}. Özgün dosyalar: {y / 'd'}") from None
        raise Hata(f"Güncelleme yapılamadı, proje önceki haline döndürüldü. Neden: {_kisa(e)}{_yeniden(p, c)}") from None
    s = [f"{len({(i['eko'], i['ad']) for i in isler})} paket güncellendi:"] + [f"- {a}" for a in dict.fromkeys(f"{i['ad']} {i['surum']} -> {i['yeni']}" for i in isler)]
    s.append({None: "Site tanımlı olmadığı için açılıp denenmedi.", "": "Site güncellemeden sonra açıldı ve ana sayfa yanıt verdi. Diğer sayfaları ayrıca deneyin."}.get(
        sonra, f"Site güncellemeden önce de sorunluydu: {once}"))
    s.append(f"Geri almak için: paket_geri_al(proje, yedek=\"{y.name}\")")
    return "\n".join(s) + _yeniden(p, c)


def paket_ekle(proje: str, ekosistem: str, ad: str, surum: str = "", risk_kabul: bool = False) -> str:
    """Projeye yeni paket ekler."""
    p = proje_yolu(proje)
    if ekosistem not in AD or not AD[ekosistem].match(ad) or (surum and not SURUM.match(surum)):
        raise Hata("ekosistem pip, npm veya nuget olmalı; ad ve sürüm geçerli yazılmalı.")
    b = kt.bul(p)
    if ekosistem not in b:
        raise Hata(f"Bu projede {EKO_AD[ekosistem]} paketi kullanılmıyor.")
    var = next((x for x in kt.paketler(p)[0] if x["eko"] == ekosistem and x["dogrudan"] and pep503(x["ad"]) == pep503(ad)), None)
    if var:
        raise Hata(f"{ad} {var['surum']} zaten kurulu. Sürüm değiştirmek için paket_guncelle.")
    py = _py_surum(p) if ekosistem == "pip" else ""
    hepsi = kt.surumler(ekosistem, ad, py)
    if not hepsi:
        raise Hata(f"'{ad}' adlı paket {EKO_AD[ekosistem]} kaydında yok veya bu Python sürümüne uymuyor. Adı kontrol edin.")
    s = surum or kt.en_yeni(ekosistem, ad, py)
    ac, ht = kt.aciklar(ekosistem, [(ad, s)]) if s in hepsi else ({}, {})
    if not surum and ac.get((ad, s)):      # en yeni sürüm açıksa, açığı olmayan en yeni sürüm
        aday = [x for x in reversed(hepsi) if x != s][:12]
        a2, h2 = kt.aciklar(ekosistem, [(ad, x) for x in aday])
        s = next((x for x in aday if (ad, x) not in h2 and not a2.get((ad, x))), s)
    if s not in hepsi:
        raise Hata(f"{ad} {s} yayında yok. En yeni: {hepsi[-1]}")
    gun = kt.ilk_yayin(ekosistem, ad)
    if (not gun or gun > (dt.date.today() - dt.timedelta(days=60)).isoformat()) and not risk_kabul:
        raise Hata(f"{ad} çok yeni bir paket (ilk yayın: {gun or 'bilinmiyor'}). Benzer adla yayılan zararlı paket olabilir. Kullanıcı kabul ederse risk_kabul=true ile çağırın.")
    ac, ht = kt.aciklar(ekosistem, [(ad, s)])
    if ac.get((ad, s)) and not risk_kabul:
        raise Hata(f"{ad} {s} sürümünde bilinen açık var" + ("" if surum else ", açığı olmayan yakın sürüm de yok") + ": "
                   + ", ".join(f"{a['no']} ({ONEM[a['onem']]})" for a in ac[(ad, s)]) + ". Kullanıcıya anlatın; kabul ederse risk_kabul=true ile çağırın.")
    c = _durdur(p)
    y = _yedekle(p, f"ekleme: {ad} {s}")
    try:
        if ekosistem == "pip":
            r = p / "requirements.txt"
            t, kod = _oku(r) if r.is_file() else ("", "utf-8")
            if not r.is_file() and any(f.name == "pyproject.toml" for f in b["pip"]):
                raise Hata("Bağımlılıklar pyproject.toml içinde; paketi oraya elle ekleyin.")
            _yaz(r, _satir_ekle(t, f"{ad}=={s}"), kod)
            if venv_python(p):
                kt.pip(p, "install", "-r", r)
                kt.pip(p, "check")
                if (p / KILIT).is_file():
                    kt.kilit_yaz(p)
        elif ekosistem == "npm":
            calis([gerekli("npm"), "install", "--no-audit", "--save", f"{ad}@{s}"], b["npm"][-1].parent if len(b["npm"]) == 1 else p)
        else:
            f = [x for x in b["nuget"] if x.name.lower().endswith("proj")]
            if len(f) != 1:
                raise Hata("Çözümde birden çok proje var; paketi eklenecek projenin klasörünü proje olarak verin.")
            calis([gerekli("dotnet"), "add", f[0], "package", ad, "--version", s], f[0].parent)
    except BaseException as e:
        _geri_yukle(p, y)
        shutil.rmtree(y)
        raise Hata(f"{ad} eklenemedi, proje önceki haline döndürüldü. Neden: {_kisa(e)}{_yeniden(p, c)}") from None
    return f"{ad} {s} eklendi." + (f" Uyarı: güvenlik denetimi yapılamadı ({ht[(ad, s)]})." if ht else "") + _yeniden(p, c)


def paket_geri_al(proje: str, yedek: str = "") -> str:
    """Paketleri bir önceki güncellemeden önceki haline döndürür."""
    p = proje_yolu(proje)
    kok = p / ".evren" / "yedek"
    hepsi = sorted((d for d in kok.iterdir() if (d / "kayit.json").is_file()), reverse=True) if kok.is_dir() else []
    if not hepsi:
        raise Hata("Bu projede paket yedeği yok.")
    kayit = {d: json.loads((d / "kayit.json").read_text(encoding="utf-8")) for d in hepsi}
    y = next((d for d in hepsi if d.name == yedek), None) if yedek else \
        next((d for d in hepsi if not kayit[d].get("geri_alindi") and not kayit[d]["neden"].startswith("geri alma")), None)
    if not y and not yedek:
        raise Hata("Geri alınacak güncelleme kalmadı.")
    if not y:
        raise Hata("Böyle bir yedek yok. Yedekler: " + ", ".join(d.name for d in hepsi[:10]))
    c = _durdur(p)
    simdi = _yedekle(p, f"geri alma öncesi ({y.name})")
    try:
        _geri_yukle(p, y)
    except Hata as e:
        raise Hata(f"Geri alma tamamlanamadı: {e}. Özgün dosyalar: {y / 'd'}") from None
    neden = kayit[y]["neden"]
    (y / "kayit.json").write_text(json.dumps({**kayit[y], "geri_alindi": True}, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"Geri alındı ({neden}). Vazgeçerseniz: paket_geri_al(proje, yedek=\"{simdi.name}\")" + _yeniden(p, c)
