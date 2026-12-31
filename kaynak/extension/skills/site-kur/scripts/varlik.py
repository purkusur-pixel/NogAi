"""Tek komutla veritabanı, yönetim paneli ve herkese açık listeler. FastAPI, Django ve Blazor projelerinde çalışır."""
from __future__ import annotations

import datetime as dt
import html
import http.cookiejar
import json
import keyword
import re
import shutil
import sqlite3
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from contextlib import closing
from pathlib import Path

import kitaplik as kt
from ortak import ATLA, SKILL, Hata, calis, dinleyen_var, gerekli, kunye_oku, ozel_klasor, proje_yolu, venv_python, yerel_getir

DESTEK = ("blazor", "django", "fastapi")
TURLER = ("metin", "uzun_metin", "sayi", "ondalik", "evet_hayir", "tarih", "secim", "iliski")
MODEL = {"fastapi": "app/modeller.py", "django": "sayfalar/models.py", "blazor": "Tablolar/Modeller.cs"}
PANEL = {"fastapi": "app/panel.py", "django": "sayfalar/panel.py", "blazor": "Tablolar/Panel.cs"}
MENU = {"fastapi": "app/templates/taban.html", "django": "sayfalar/templates/taban.html", "blazor": "Components/Layout/AnaDuzen.razor"}
VT = {"fastapi": "site.db", "django": "db.sqlite3", "blazor": "site.db"}
PAROLA = "yonetici-parolasi.txt"

YASAK_YOL = {"panel", "giris", "cikis", "api", "static", "saglik", "docs", "openapi", "yonetim", "hata", "bulunamadi", "framework"}
YASAK_SINIF = {"taban", "date", "decimal", "numeric", "string", "text", "mapped", "foreignkey", "models", "kayit", "alan", "tablo", "panel", "site",
               "tablolar", "veritabani", "varlikattribute", "varlik", "alanturu", "seceneklerattribute", "secenekler", "tasarimfabrikasi", "system", "microsoft",
               "object", "type", "components", "true", "false", "none", "key", "column", "table", "display", "required", "hata", "index", "yonetim", "giris", "app", "routes", "bulunamadi", "datatype", "maxlength"}
YASAK_ALAN = {"id", "pk", "date", "decimal", "numeric", "string", "text", "mapped", "metadata", "registry", "objects", "save", "delete", "clean", "check", "panel",
              "models", "relationship", "mapped_column", "foreignkey", "full_clean", "validate_constraints", "validate_unique", "refresh_from_db", "from_db",
              "tostring", "gettype", "equals", "gethashcode", "memberwiseclone", "finalize", "csrf", "str", "sum", "int", "bool"} | set(keyword.kwlist)


# ------------------------------------------------------------------ adlar
def _ascii(s: str) -> list[str]:
    s = str(s).replace("ı", "i").replace("İ", "I")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.findall(r"[A-Za-z0-9]+", s)


def _pascal(s: str) -> str:
    return "".join(x[0].upper() + x[1:] for x in _ascii(s))


def _yilan(s: str) -> str:
    return "_".join(x.lower() for x in _ascii(s))


def _metin(x, neyin: str, n: int = 60) -> str:
    s = re.sub(r"\s+", " ", str(x or "")).strip()
    if not s or len(s) > n or not _ascii(s) or not _ascii(s)[0][0].isalpha() or re.search(r'["\\{}<>]', s):
        raise Hata(f"{neyin} harfle başlayan, en çok {n} karakterlik bir ad olmalı: {s[:80]!r}")
    return s


def _var_olanlar(p: Path, t: str) -> dict[str, dict]:
    """Model dosyasındaki tablolar: sadeleşmiş ad → sınıf ve yol. Kaynak dosyanın kendisidir."""
    m = (p / MODEL[t]).read_text(encoding="utf-8-sig") if (p / PANEL[t]).is_file() else ""
    out = {}
    if t == "blazor":
        for yol, ad, sinif in re.findall(r'\[Varlik\("([^"]+)", "([^"]+)".*?\n\s*public (?:\w+ )*?class (\w+)', m):
            out[_yilan(ad)] = {"sinif": sinif, "yol": yol}
    else:
        for sinif, govde in re.findall(r"^class (\w+)\(.*?\):\n(.*?)(?=^class |\Z)", m, re.S | re.M):
            b = re.search(r'(?:__panel__|PANEL) = \{"yol": "([^"]+)", "ad": "([^"]+)"', govde)
            if b:
                out[_yilan(b[2])] = {"sinif": sinif, "yol": b[1]}
    return out


def coz(varliklar, p: Path, t: str) -> list[dict]:
    """Tarifi denetler, kodda kullanılacak adları üretir."""
    if isinstance(varliklar, str):
        try:
            varliklar = json.loads(varliklar)
        except ValueError:
            raise Hata("varliklar geçerli bir JSON listesi değil.") from None
    if not isinstance(varliklar, list) or not varliklar or not all(isinstance(v, dict) for v in varliklar):
        raise Hata("varliklar bir liste olmalı: [{\"ad\": \"Ürün\", \"cogul\": \"Ürünler\", \"alanlar\": [{\"ad\": \"Ad\", \"tur\": \"metin\", \"zorunlu\": true}]}]")
    if len(varliklar) > 30:
        raise Hata("Tek seferde en çok 30 tablo.")
    tanidik = _var_olanlar(p, t)
    siniflar, yollar = {x["sinif"].lower() for x in tanidik.values()}, {x["yol"] for x in tanidik.values()}
    out = []
    for v in varliklar:
        ad, cogul = _metin(v.get("ad"), "Tablo adı"), _metin(v.get("cogul"), "cogul (tablonun çoğul adı)")
        sinif, yol = _pascal(ad), _yilan(cogul).replace("_", "-")
        if sinif.lower() in YASAK_SINIF or keyword.iskeyword(sinif):
            sinif += "Kaydi"
        if yol in YASAK_YOL:
            yol += "-listesi"
        if sinif.lower() in siniflar or yol in yollar or _yilan(ad) in tanidik:
            raise Hata(f"{ad} ({yol}) zaten var veya iki kez yazılmış. Var olan tabloya alan eklemek için {MODEL[t]} dosyasını düzenleyip site_veritabani_guncelle kullanın.")
        siniflar.add(sinif.lower()), yollar.add(yol)
        tanidik[_yilan(ad)] = {"sinif": sinif, "yol": yol}
        out.append({"ad": ad, "cogul": cogul, "sinif": sinif, "yol": yol, "acik": v.get("herkese_acik") is True, "alanlar": v.get("alanlar")})
    for v in out:
        if not isinstance(v["alanlar"], list) or not 1 <= len(v["alanlar"]) <= 40 or not all(isinstance(a, dict) for a in v["alanlar"]):
            raise Hata(f"{v['ad']}: alanlar 1 ile 40 arasında alan içeren bir liste olmalı.")
        adlar, alanlar = {v["sinif"].lower()}, []
        for a in v["alanlar"]:
            et = _metin(a.get("ad"), f"{v['ad']} alan adı")
            tur = str(a.get("tur") or "metin").strip().lower()
            if tur not in TURLER:
                raise Hata(f"{v['ad']}.{et}: tur şunlardan biri olmalı: {', '.join(TURLER)}")
            y = {"etiket": et, "tur": tur, "zorunlu": a.get("zorunlu") is True, "py": _yilan(et), "cs": _pascal(et)}
            if y["py"] in YASAK_ALAN or y["cs"].lower() == v["sinif"].lower():
                y["py"], y["cs"] = y["py"] + "_alani", y["cs"] + "Alani"
            if tur == "secim":
                s = a.get("secenekler")
                if not isinstance(s, list) or not s:
                    raise Hata(f"{v['ad']}.{et}: secim türünde secenekler listesi gerekli.")
                y["secenekler"] = list(dict.fromkeys(_secenek(x) for x in s))
            kullanilan = {y["py"], y["cs"].lower()}
            if tur == "iliski":
                h = tanidik.get(_yilan(a.get("iliski") or ""))
                if not h:
                    raise Hata(f"{v['ad']}.{et}: iliski başka bir tablonun adı olmalı. Bilinenler: {', '.join(x['sinif'] for x in tanidik.values())}")
                y["hedef"] = h
                kullanilan |= {y["py"] + "_id", y["cs"].lower() + "id"}
            if kullanilan & adlar:
                raise Hata(f"{v['ad']}: {et} alanı başka bir alanla aynı adı alıyor. Birini değiştirin.")
            adlar |= kullanilan
            alanlar.append(y)
        v["alanlar"] = alanlar
    return out


def _secenek(x) -> str:
    s = re.sub(r"\s+", " ", str(x)).strip()
    if not s or len(s) > 100 or re.search(r'["\\]', s):
        raise Hata(f"Seçenek 1 ile 100 karakter arasında olmalı, tırnak ve ters bölü içermemeli: {s[:60]!r}")
    return s


# ------------------------------------------------------------------ kod üretimi
_j = lambda x: json.dumps(x, ensure_ascii=False)          # tırnak, ters bölü ve satır sonu denetlendi: Python ve C# metni olarak da geçerli


def _baslik_alani(v: dict) -> dict | None:
    return next((a for a in v["alanlar"] if a["tur"] == "metin"), None)


def _fastapi(v: dict) -> str:
    s = [f"class {v['sinif']}(Taban):", f'    __tablename__ = {_j(v["yol"].replace("-", "_"))}',
         f'    __panel__ = {{"yol": {_j(v["yol"])}, "ad": {_j(v["ad"])}, "cogul": {_j(v["cogul"])}, "acik": {v["acik"]}}}', "",
         "    id: Mapped[int] = mapped_column(primary_key=True)"]
    tip = {"metin": ("str", "String(200)"), "uzun_metin": ("str", "Text"), "sayi": ("int", ""), "ondalik": ("Decimal", "Numeric(12, 2)"),
           "evet_hayir": ("bool", ""), "tarih": ("date", ""), "secim": ("str", "String(100)")}
    for a in v["alanlar"]:
        info = {"etiket": a["etiket"], "tur": a["tur"], **({"secenekler": a["secenekler"]} if "secenekler" in a else {})}
        if a["tur"] == "iliski":
            info["iliski"] = a["py"]
            t = "int" if a["zorunlu"] else "int | None"
            s.append(f'    {a["py"]}_id: Mapped[{t}] = mapped_column(ForeignKey({_j(a["hedef"]["yol"].replace("-", "_") + ".id")}), index=True, info={_j(info)})')
            s.append(f'    {a["py"]}: Mapped["{a["hedef"]["sinif"]}{"" if a["zorunlu"] else " | None"}"] = relationship(foreign_keys=[{a["py"]}_id], remote_side="{a["hedef"]["sinif"]}.id")')
            continue
        t, sutun = tip[a["tur"]]
        t = t if a["zorunlu"] or a["tur"] == "evet_hayir" else t + " | None"
        s.append(f'    {a["py"]}: Mapped[{t}] = mapped_column({sutun + ", " if sutun else ""}{"default=False, " if a["tur"] == "evet_hayir" else ""}info={_j(info)})')
    b = _baslik_alani(v)
    s += ["", "    def __str__(self) -> str:", f'        return {"self." + b["py"] + " or " if b else ""}f"{v["ad"]} {{self.id}}"']
    return "\n".join(s)


def _django(v: dict) -> str:
    s = [f"class {v['sinif']}(models.Model):", f'    PANEL = {{"yol": {_j(v["yol"])}, "ad": {_j(v["ad"])}, "cogul": {_j(v["cogul"])}, "acik": {v["acik"]}}}', ""]
    for a in v["alanlar"]:
        e, bos = _j(a["etiket"]), "" if a["zorunlu"] else ", null=True, blank=True"
        metin_bos = "" if a["zorunlu"] else ', blank=True, default=""'
        s.append(f"    {a['py']} = models." + {
            "metin": lambda: f"CharField({e}, max_length=200{metin_bos})",
            "uzun_metin": lambda: f"TextField({e}{metin_bos})",
            "sayi": lambda: f"BigIntegerField({e}{bos})",
            "ondalik": lambda: f"DecimalField({e}, max_digits=12, decimal_places=2{bos})",
            "evet_hayir": lambda: f"BooleanField({e}, default=False)",
            "tarih": lambda: f"DateField({e}{bos})",
            "secim": lambda: f"CharField({e}, max_length=100, choices=[{', '.join(f'({_j(x)}, {_j(x)})' for x in a['secenekler'])}]{metin_bos})",
            "iliski": lambda: f'ForeignKey("{a["hedef"]["sinif"]}", verbose_name={e}, on_delete=models.PROTECT, related_name="+"{bos})',
        }[a["tur"]]())
    b = _baslik_alani(v)
    s += ["", "    class Meta:", f"        verbose_name = {_j(v['ad'])}", f"        verbose_name_plural = {_j(v['cogul'])}", "",
          "    def __str__(self):", f'        return {"self." + b["py"] + " or " if b else ""}f"{v["ad"]} {{self.pk}}"']
    return "\n".join(s)


def _blazor(v: dict) -> str:
    s = [f'[Varlik({_j(v["yol"])}, {_j(v["ad"])}, {_j(v["cogul"])}{", Acik = true" if v["acik"] else ""})]', f"public class {v['sinif']} : Kayit", "{"]
    for a in v["alanlar"]:
        t, z = a["tur"], a["zorunlu"]
        ek = {"metin": ", MaxLength(200)", "uzun_metin": ", DataType(DataType.MultilineText)", "ondalik": ', Column(TypeName = "decimal(12,2)")',
              "secim": f", MaxLength(100), Secenekler({', '.join(map(_j, a.get('secenekler', [])))})"}.get(t, "")
        if t == "iliski":
            s += [f'    [Display(Name = {_j(a["etiket"])}), ForeignKey(nameof({a["cs"]}))]', f'    public long{"" if z else "?"} {a["cs"]}Id {{ get; set; }}',
                  f'    public {a["hedef"]["sinif"]}? {a["cs"]} {{ get; set; }}', ""]
            continue
        tip = {"sayi": "long", "ondalik": "decimal", "evet_hayir": "bool", "tarih": "DateOnly"}.get(t, "string")
        s += [f'    [Display(Name = {_j(a["etiket"])}){ek}]',
              f'    public {tip}{"" if z or t == "evet_hayir" else "?"} {a["cs"]} {{ get; set; }}' + (' = "";' if z and tip == "string" else ""), ""]
    b = _baslik_alani(v)
    yedek = f'$"{v["ad"]} {{Id}}"'
    s += [f'    public override string ToString() => {f"string.IsNullOrEmpty({b["cs"]}) ? {yedek} : {b["cs"]}" if b else yedek};', "}"]
    return "\n".join(s)


URET = {"fastapi": _fastapi, "django": _django, "blazor": _blazor}


# ------------------------------------------------------------------ projeye ekleme
def _degistir(f: Path, eski: str, yeni: str) -> None:
    ham = f.read_bytes().decode("utf-8-sig")
    crlf = "\r\n" in ham
    t = ham.replace("\r\n", "\n")
    if t.count(eski) != 1:
        raise Hata(f"{f.name} hazır şablondaki düzende değil; şu satır bulunamadı: {eski.strip().splitlines()[0]}")
    t = t.replace(eski, yeni)
    f.write_bytes((t.replace("\n", "\r\n") if crlf else t).encode("utf-8"))


def katman_ekle(p: Path, t: str) -> None:
    """Veritabanı, giriş ve panel dosyaları. Projede zaten varsa dokunmaz."""
    if (p / PANEL[t]).is_file():
        return
    k = SKILL / "varlik"
    atla = {"requirements.ek", "form.html"}
    for f in sorted((k / t).rglob("*")):
        g = f.relative_to(k / t)
        if f.is_file() and f.name not in atla and "__pycache__" not in g.parts:
            if (p / g).exists():
                raise Hata(f"{g.as_posix()} projede zaten var; veritabanı katmanı üzerine yazmadı.")
            (p / g).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, p / g)
    stil = {"fastapi": "app/static", "django": "sayfalar/static", "blazor": "wwwroot"}[t]
    shutil.copyfile(k / "ortak/panel.css", p / stil / "panel.css")
    if t == "blazor":
        _degistir(p / "Program.cs", "using Microsoft.AspNetCore.HttpOverrides;\n", "using Microsoft.AspNetCore.HttpOverrides;\nusing Site.Tablolar;\n")
        _degistir(p / "Program.cs", "builder.Services.AddRazorComponents().AddInteractiveServerComponents();\n",
                  "builder.Services.AddRazorComponents().AddInteractiveServerComponents();\nbuilder.Services.PanelEkle(veri);\n")
        _degistir(p / "Program.cs", "app.UseAntiforgery();\n", "app.PanelBagla(veri);\napp.UseAntiforgery();\n")
        return
    sab = p / MENU[t]
    csrf = "{% csrf_token %}" if t == "django" else '<input type="hidden" name="csrf" value="{{ csrf }}">'
    (sab.parent / "panel").mkdir(exist_ok=True)
    for f in [*(k / "ortak/panel").iterdir(), k / t / "form.html"]:
        (sab.parent / "panel" / f.name).write_text(f.read_text(encoding="utf-8").replace("@@CSRF@@", csrf), encoding="utf-8")
    if t == "fastapi":
        (p / "gecisler/versions").mkdir(parents=True, exist_ok=True)
        r = p / "requirements.txt"
        r.write_text(r.read_text(encoding="utf-8").rstrip("\n") + "\n" + (k / "fastapi/requirements.ek").read_text(encoding="utf-8"), encoding="utf-8")
        m = p / "app/main.py"
        _degistir(m, "from app import ayarlar\n", "from app import ayarlar, panel\n")
        m.write_text(m.read_text(encoding="utf-8").rstrip("\n") + "\n\n\npanel.bagla(app, sablonlar)\n", encoding="utf-8")
    else:
        _degistir(p / "proje/urls.py", "from django.urls import path\n", "from django.urls import include, path\n")
        _degistir(p / "proje/urls.py", '    path("yonetim/", admin.site.urls),\n', '    path("yonetim/", admin.site.urls),\n    path("", include("sayfalar.panel_urls")),\n')
        _degistir(p / "sayfalar/apps.py", '    name = "sayfalar"\n', '''    name = "sayfalar"

    def ready(self):
        from django.db.backends.signals import connection_created
        from django.db.models.signals import post_migrate

        from sayfalar.arama import isleve_ekle
        from sayfalar.yonetici import ac

        connection_created.connect(isleve_ekle)
        post_migrate.connect(ac, sender=self)
''')
        (p / "sayfalar/admin.py").write_text('from django.apps import apps\nfrom django.contrib import admin\n\nfor model in apps.get_app_config("sayfalar").get_models():\n'
                                             '    if not admin.site.is_registered(model):\n        admin.site.register(model)\n', encoding="utf-8")


def modelleri_yaz(p: Path, t: str, v: list[dict]) -> None:
    f = p / MODEL[t]
    ham = f.read_text(encoding="utf-8-sig").rstrip("\n")
    ara = "\n\n" if t == "blazor" else "\n\n\n"
    f.write_text(ham + ara + ara.join(URET[t](x) for x in v) + "\n", encoding="utf-8")
    acik = [x for x in v if x["acik"]]
    m = p / MENU[t]
    s = m.read_text(encoding="utf-8")
    yer = re.search(r'(<nav aria-label="Ana menü">.*?)(\n\s*</nav>)', s, re.S)
    if acik and yer:
        bosluk = "      " if t == "blazor" else "        "
        ek = "".join(f'\n{bosluk}<a href="/{x["yol"]}">{html.escape(x["cogul"])}</a>' for x in acik)
        m.write_text(s[:yer.end(1)] + ek + s[yer.end(1):], encoding="utf-8")


def _ef_surum(p: Path) -> tuple[Path, str]:
    proj = next(p.glob("*.csproj"))
    m = re.search(r"<TargetFramework>net(\d+)", proj.read_text(encoding="utf-8-sig"))
    return proj, m[1] if m else "10"


def paketleri_kur(p: Path, t: str, ilk: bool) -> None:
    """Veritabanı paketleri. Django'da ek paket gerekmez."""
    if t == "fastapi":
        kt.pip(p, "install", "-r", p / "requirements.txt", *(["-c", p / kt.KILIT] if (p / kt.KILIT).exists() else []))
        r = p / "requirements.txt"
        s = {kt.pep503(kt.gereksinim(x).name): kt.gereksinim(x) for x in kt.donuk(p)}
        r.write_text("\n".join(x if re.search(r"[=<>~]", x) or kt.pep503(x) not in s else f"{x}{s[kt.pep503(x)].specifier}"
                               for x in r.read_text(encoding="utf-8").splitlines()) + "\n", encoding="utf-8")
        kt.kilit_yaz(p)
    elif t == "blazor":
        dn = gerekli("dotnet")
        proj, ana = _ef_surum(p)
        surum = kt.en_yeni("nuget", "Microsoft.EntityFrameworkCore.Sqlite", ana_surum=int(ana))
        if not surum:
            raise Hata("Entity Framework sürümü NuGet'ten okunamadı.")
        if "EntityFrameworkCore.Sqlite" not in proj.read_text(encoding="utf-8-sig"):
            _degistir(proj, "\n</Project>", f'''
  <ItemGroup>
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="{surum}" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Design" Version="{surum}" PrivateAssets="all" />
  </ItemGroup>

</Project>''')
        (p / ".config").mkdir(exist_ok=True)
        (p / ".config/dotnet-tools.json").write_text(json.dumps({"version": 1, "isRoot": True, "tools": {"dotnet-ef": {"version": surum, "commands": ["dotnet-ef"]}}}, indent=2) + "\n", encoding="utf-8")
        calis([dn, "tool", "restore"], p)


def gecis_uret(p: Path, t: str, ad: str) -> bool:
    """Modeldeki değişikliği veritabanı adımına çevirir. Değişiklik yoksa False."""
    ad = _yilan(ad)[:50] or "guncelleme"
    kl = p / {"fastapi": "gecisler/versions", "django": "sayfalar/migrations", "blazor": "Tablolar/Gecisler"}[t]
    once = set(kl.glob("*.*")) if kl.is_dir() else set()
    if t == "django":
        py = venv_python(p)
        kod, out = calis([py, "manage.py", "makemigrations", "sayfalar", "--no-input", "-n", ad], p, hata_ver=False)
        if kod:
            raise Hata("Veritabanı adımı üretilemedi. Dolu tabloya eklenen yeni alan boş bırakılabilir olmalı (null=True, blank=True) ya da default almalı.\n" + out.strip()[-1500:])
    elif t == "fastapi":
        py = venv_python(p)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as g:
            # Fark, adımların boş bir veritabanına uygulanmış haliyle bulunur; kullanıcının verisine dokunulmaz.
            ek = {"VERI_KLASORU": g, "GIZLI_ANAHTAR": "uretim"}
            if once:
                calis([py, "-m", "alembic", "upgrade", "head"], p, ek=ek)
            no = f"{len([x for x in once if x.suffix == '.py']) + 1:04d}"
            calis([py, "-m", "alembic", "revision", "--autogenerate", "-m", ad, "--rev-id", no], p, ek=ek)
        for f in set(kl.glob("*.py")) - once:
            if not re.search(r"^    (op\.|with op)", f.read_text(encoding="utf-8"), re.M):
                f.unlink()
    else:
        dn = gerekli("dotnet")
        calis([dn, "build", "--nologo", "-v", "q"], p)
        kod, out = calis([dn, "ef", "migrations", "has-pending-model-changes", "--no-build"], p, hata_ver=False)
        if once and kod == 0:
            return False
        sinif = "G" + dt.datetime.now().strftime("%y%m%d%H%M%S") + _pascal(ad.replace("_", " "))
        calis([dn, "ef", "migrations", "add", sinif, "--no-build", "-o", "Tablolar/Gecisler"], p)
        calis([dn, "build", "--nologo", "-v", "q"], p)
    return set(kl.glob("*.*")) != once


# ------------------------------------------------------------------ yedek
def _kaynaklar(p: Path) -> list[Path]:
    return [f for f in p.rglob("*") if f.is_file() and not any(x in ATLA or x == "veri" for x in f.relative_to(p).parts)]


class Yedek:
    """Kaynak dosyaların ve veritabanının önceki hali; iş yarıda kalırsa geri konur."""

    def __init__(self, p: Path, t: str):
        self.p, self.vt = p, p / "veri" / VT[t]
        self.k = ozel_klasor(p) / "yedek-veritabani" / dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]
        for f in _kaynaklar(p):
            h = self.k / "kaynak" / f.relative_to(p)
            h.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, h)
        if self.vt.is_file():
            with closing(sqlite3.connect(self.vt)) as a, closing(sqlite3.connect(self.k / self.vt.name)) as b:
                a.backup(b)

    def geri(self) -> None:
        for f in _kaynaklar(self.p):
            if not (self.k / "kaynak" / f.relative_to(self.p)).exists():
                f.unlink()
        for f in (self.k / "kaynak").rglob("*"):
            if f.is_file():
                h = self.p / f.relative_to(self.k / "kaynak")
                h.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, h)
        for ek in ("", "-wal", "-shm", "-journal"):
            self.vt.with_name(self.vt.name + ek).unlink(missing_ok=True)
        if (self.k / self.vt.name).is_file():
            shutil.copyfile(self.k / self.vt.name, self.vt)


# ------------------------------------------------------------------ deneme
def dene(p: Path, t: str, port: int) -> list[str]:
    """Çalışan sitede sayfaları açar, yönetici olarak girer. Kayıt eklemez. Sorunları döndürür."""
    sorun = []

    def bak(yol, beklenen):
        d = yerel_getir(port, yol, 40)[0]
        if d != beklenen:
            sorun.append(f"{yol}: {d}")

    bak("/saglik", 200)
    bak("/panel", 303 if t == "fastapi" else 302)
    tablolar = _var_olanlar(p, t).values()
    kaynak = (p / MODEL[t]).read_text(encoding="utf-8-sig")
    for x in tablolar:
        acik = re.search(rf'"{re.escape(x["yol"])}".*?(Acik = true|"acik": True)', kaynak)
        bak(f"/{x['yol']}", 200 if acik else 404)
        bak(f"/api/{x['yol']}", 200 if acik else 404)
    f = p / "veri" / PAROLA
    if not f.is_file():
        return sorun
    ac = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    kok = f"http://127.0.0.1:{port}"
    try:
        s = ac.open(kok + "/giris", timeout=40).read().decode()
        d = {html.unescape(a): html.unescape(b) for a, b in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', s)}
        ad, parola = ("Ad", "Parola") if t == "blazor" else ("ad", "parola")
        y = ac.open(kok + "/giris", urllib.parse.urlencode({**d, ad: "yonetici", parola: f.read_text(encoding="utf-8").strip()}).encode(), timeout=40)
        if not y.url.endswith("/panel"):
            sorun.append("yönetici girişi olmadı")
        for x in tablolar:
            for yol in (f"/panel/{x['yol']}", f"/panel/{x['yol']}/yeni"):
                ac.open(kok + yol, timeout=40).read()
    except urllib.error.HTTPError as e:
        if e.code == 401 and t == "django":
            return sorun                       # kullanıcı parolayı panelden değiştirmiş; dosyadaki eskidi
        sorun.append(f"{urllib.parse.urlsplit(e.url).path}: {e.code}")
    except OSError as e:
        sorun.append(f"giriş denenemedi: {e}")
    return sorun


def ozet(p: Path, t: str, port: int, yeni: list[dict] | None = None) -> str:
    s = [f"Yönetim paneli: http://127.0.0.1:{port}/panel (kullanıcı adı: yonetici, parola: {p.name}/veri/{PAROLA} dosyasında)"]
    for x in yeni or []:
        s.append(f"- {x['cogul']}: /panel/{x['yol']}" + (f", herkese açık: /{x['yol']} ve /api/{x['yol']}" if x["acik"] else ", yalnızca yönetici görür"))
    s.append(f"Tablolar: {MODEL[t]}. Veritabanı: veri/{VT[t]}")
    return "\n".join(s)


# ------------------------------------------------------------------ araçlar
def _hazirla(proje: str) -> tuple[Path, dict, str]:
    p = proje_yolu(proje)
    k = kunye_oku(p)
    if k["teknoloji"] not in DESTEK:
        raise Hata(f"Hazır veritabanı katmanı {', '.join(DESTEK)} projelerinde var; bu proje {k['teknoloji']}.")
    return p, k, k["teknoloji"]


def _uygula(p: Path, k: dict, t: str, is_yap) -> tuple[str, Yedek]:
    """Siteyi durdurur, işi yapar, siteyi açıp dener. Olmazsa kaynakları ve veritabanını eski haline getirir."""
    import kur
    c = kur._calisan(p)
    if c:
        kur.site_durdur(str(p))
    elif dinleyen_var(k["port"]):
        raise Hata(f"{k['port']} portunu başka bir program kullanıyor.")
    y = Yedek(p, t)
    try:
        is_yap()
        if t == "django":
            calis([venv_python(p), "manage.py", "migrate", "--no-input"], p)
        elif t == "fastapi":
            kod, out = calis([venv_python(p), "-c", "from app import veritabani; veritabani.guncelle()"], p, hata_ver=False)
            if kod:
                neden = "Dolu tabloya eklenen yeni alan boş bırakılabilir olmalı (Mapped[... | None]).\n" if "NOT NULL" in out else ""
                raise Hata(f"Veritabanı adımı uygulanamadı. {neden}{out.strip()[-1000:]}")
        mesaj = kur._baslat(p, k, bool(c and c.get("ag")))
        sorun = dene(p, t, k["port"])
        if sorun:
            raise Hata("Site açıldı ama deneme geçmedi: " + "; ".join(sorun) + "\n" + kur._gunluk(p, 30))
        return mesaj, y
    except BaseException as e:
        if kur._calisan(p):
            kur.site_durdur(str(p))
        y.geri()
        if t == "fastapi":
            kt.pip(p, "install", "-r", p / "requirements.txt", hata_ver=False)
        if isinstance(e, Hata):
            son = ""
            if c:
                try:
                    son = "\n" + kur._baslat(p, k, bool(c.get("ag")), sure=60 if t == "blazor" else 20)
                except Hata:
                    son = "\nSite bu haliyle açılmıyor. Dosyadaki hatayı düzeltip aynı aracı yeniden çağırın."
            raise Hata(f"{e}\n\nDosyalar ve veritabanı önceki haline getirildi.{son}") from None
        raise


def site_varlik_ekle(proje: str, varliklar: list) -> str:
    """Projeye yeni tablolar, panel sayfaları ve isteğe bağlı açık listeler ekler."""
    p, k, t = _hazirla(proje)
    v = coz(varliklar, p, t)

    def yap():
        ilk = not (p / PANEL[t]).is_file()
        katman_ekle(p, t)
        modelleri_yaz(p, t, v)
        if ilk:
            paketleri_kur(p, t, ilk)
        gecis_uret(p, t, "ekle " + " ".join(x["yol"] for x in v))
    mesaj, _ = _uygula(p, k, t, yap)
    return f"{mesaj}\n{ozet(p, t, k['port'], v)}"


def site_veritabani_guncelle(proje: str, ad: str = "guncelleme") -> str:
    """Model dosyasındaki değişikliği veritabanına uygular; önce yedek alır."""
    p, k, t = _hazirla(proje)
    if not (p / PANEL[t]).is_file():
        raise Hata("Bu projede hazır veritabanı katmanı yok. Önce site_varlik_ekle.")
    oldu = []
    mesaj, y = _uygula(p, k, t, lambda: oldu.append(gecis_uret(p, t, ad)))
    if not oldu[0]:
        return f"Modelde yeni değişiklik yok; bekleyen adım varsa uygulandı. {mesaj}"
    return f"Veritabanı güncellendi. {mesaj}\nÖnceki veritabanı ve kaynak: {y.k.relative_to(p).as_posix()}"
