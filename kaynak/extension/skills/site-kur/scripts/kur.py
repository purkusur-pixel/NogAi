"""Site ve uygulama kurma, yerelde çalıştırma, önizleme."""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import webbrowser
from pathlib import Path

from evren_sdk import calisma_klasoru, cikti_yolu

from ortak import (ATLA, KUNYE, NETLI, PYTHONLU, SKILL, TEKNOLOJILER, WIN, Hata, ag_adresi, agac_durdur, arkada_baslat, bilgi, bos_port,
                   calis, dinleyen_var, durum_oku, durum_yaz, env_oku, gerekli, gizli_uret, gunluk_yolu, kunye_oku, kunye_yaz,
                   ortam, port_durumu, port_iste, port_sayi, program, proje_yolu, projeler, slug, surec_baslangici, tarayici,
                   venv_python, yerel_getir)
import kitaplik
import varlik


# ------------------------------------------------------------------ ortam ve port
def site_ortam() -> str:
    """Kurulu geliştirme araçlarını ve kullanılabilecek teknolojileri listeler."""
    def surum(ad, *a):
        y = program(ad)
        if not y:
            return None
        r = subprocess.run([y, *a], capture_output=True, text=True, env=ortam(), timeout=60)
        return r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else None
    dn, nd = surum("dotnet", "--version"), surum("node", "--version")
    s = [f"Python {sys.version.split()[0]}: hazır (fastapi, django, flask, statik)",
         f".NET SDK {dn}: hazır (razor, blazor)" if dn else ".NET SDK yok (razor ve blazor için gerekli). " + _kurma("dotnet"),
         f"Node.js {nd}: hazır (express)" if nd else "Node.js yok (express için gerekli). " + _kurma("node"),
         "Diğer diller (site_tanit ile): " + (", ".join(b for a, b in (("php", "PHP"), ("composer", "Composer"), ("go", "Go"), ("java", "Java"), ("mvn", "Maven"),
                                                                       ("ruby", "Ruby"), ("cargo", "Rust")) if program(a)) or "kurulu olan yok"),
         "Tarayıcı ile ekran görüntüsü: " + ("hazır" if tarayici() else "Edge veya Chrome bulunamadı")]
    return "\n".join(s)


def _kurma(ad):
    from ortak import KURMA
    return KURMA[ad]


def site_port(port: int, proje: str = "") -> str:
    """Portun boş olup olmadığına bakar; proje verilirse o projenin portunu değiştirir."""
    n = port_sayi(port)
    if proje:
        p = proje_yolu(proje)
        k = kunye_oku(p)
        if k["port"] == n:
            return f"Proje zaten {n} portunu kullanıyor."
        port_iste(n)
        calisiyor = _calisan(p)
        k["port"] = n
        kunye_yaz(p, k)
        if calisiyor:
            site_durdur(proje)
            return f"Port {n} yapıldı. " + _baslat(p, k, calisiyor.get("ag", False))
        return f"Port {n} yapıldı."
    d = port_durumu(n)
    return f"{n} portu dolu: {d}. Yakındaki boş portlar: {_bos_uc(n)}" if d else f"{n} portu boş."


def _bos_uc(n):
    out = []
    while len(out) < 3:
        n = bos_port(n + 1)
        out.append(str(n))
    return ", ".join(out)


# ------------------------------------------------------------------ kurma
def site_kur(ad: str, teknoloji: str, port: int = 0, baslik: str = "", aciklama: str = "", klasor: str = "",
             varliklar: list | None = None) -> str:
    """Yeni site veya uygulama projesi kurar."""
    teknoloji = str(teknoloji).strip().lower()
    if teknoloji not in TEKNOLOJILER:
        raise Hata(f"Hazır şablonu olan teknolojiler: {', '.join(TEKNOLOJILER)}. Başka teknoloji için projeyi kendi komutuyla kurup site_tanit kullanın.")
    kimlik = slug(ad)
    port = port_iste(port) if port else bos_port(8000)
    if varliklar and teknoloji not in varlik.DESTEK:
        raise Hata(f"varliklar yalnızca {', '.join(varlik.DESTEK)} ile kullanılabilir.")
    if teknoloji in NETLI:
        gerekli("dotnet")
    if teknoloji == "express":
        gerekli("node"), gerekli("npm")

    kok = calisma_klasoru().resolve()
    p = (kok / (klasor or kimlik)).resolve()
    if p == kok or kok not in p.parents:
        raise Hata("Proje, açık klasörün içinde yeni bir alt klasöre kurulur.")
    if p.exists() and any(p.iterdir()):
        raise Hata(f"{p.name} klasörü zaten dolu. Başka bir ad verin.")
    v = varlik.coz(varliklar, p, teknoloji) if varliklar else []
    vardi = p.exists()
    try:
        _sablon_yaz(p, kimlik, teknoloji, baslik or ad, aciklama)
        k = {"ad": kimlik, "teknoloji": teknoloji, "port": port}
        kunye_yaz(p, k)
        if teknoloji in PYTHONLU:
            kitaplik.venv_kur(p)
            kitaplik.pip_kur_ve_kilitle(p, ilk=True)
            if v:
                _tablolar(p, teknoloji, v)
            if teknoloji == "django":
                calis([venv_python(p), "manage.py", "migrate", "--no-input"], p)
        elif teknoloji == "express":
            calis([gerekli("npm"), "install", "--ignore-scripts", "--no-audit", "express@latest", "ejs@latest"], p)
        elif v:
            _tablolar(p, teknoloji, v)
        elif teknoloji in NETLI:
            calis([gerekli("dotnet"), "build", "--nologo", "-v", "q"], p)
    except BaseException:
        shutil.rmtree(p, ignore_errors=True)   # yalnızca bu çağrının yazdıkları: klasör başta boştu
        if vardi:
            p.mkdir(exist_ok=True)
        raise
    if v:
        mesaj = _baslat(p, k)
        sorun = varlik.dene(p, teknoloji, port)
        return (f"{TEKNOLOJILER[teknoloji]} projesi kuruldu ve açıldı: {p}\n{mesaj}\n{varlik.ozet(p, teknoloji, port, v)}\n"
                + ("Denenen sayfalarda sorun var: " + "; ".join(sorun) if sorun else "Sağlık adresi, yönetici girişi, panel ve liste sayfaları denendi, açılıyor."))
    return (f"{TEKNOLOJILER[teknoloji]} projesi kuruldu: {p}\nPort: {port}\n"
            f"Dosyalar:\n{_agac(p)}\n\nSonraki adım: site_calistir(proje=\"{p.relative_to(kok).as_posix()}\")")


def _tablolar(p: Path, t: str, v: list[dict]) -> None:
    varlik.katman_ekle(p, t)
    varlik.modelleri_yaz(p, t, v)
    varlik.paketleri_kur(p, t, True)
    varlik.gecis_uret(p, t, "ilk")


def _sablon_yaz(p: Path, kimlik: str, tek: str, baslik: str, aciklama: str) -> None:
    kaynak = SKILL / "sablonlar"
    shutil.copytree(kaynak / tek, p, dirs_exist_ok=True)
    stil = {"fastapi": "app/static", "flask": "static", "django": "sayfalar/static", "express": "public", "razor": "wwwroot", "blazor": "wwwroot", "statik": "public"}[tek]
    (p / stil).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(kaynak / "ortak/stil.css", p / stil / "stil.css")
    shutil.copyfile(kaynak / "ortak/gitignore", p / ".gitignore")
    if tek != "statik":
        (p / "site.json").write_text(json.dumps({"baslik": baslik, "aciklama": aciklama}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        ornek = (kaynak / "ortak/env.example").read_text(encoding="utf-8")
        (p / ".env.example").write_text(ornek, encoding="utf-8")
        (p / ".env").write_text(ornek.split("\n", 1)[1].replace("GIZLI_ANAHTAR=", "GIZLI_ANAHTAR=" + gizli_uret()), encoding="utf-8")
        if not WIN:
            (p / ".env").chmod(0o600)
    degis = {"@@AD@@": kimlik, "@@BASLIK_HTML@@": html.escape(baslik), "@@ACIKLAMA_HTML@@": html.escape(aciklama)}
    if tek in NETLI:
        s = subprocess.run([gerekli("dotnet"), "--version"], capture_output=True, text=True, env=ortam(), cwd=p).stdout.strip()
        if not re.match(r"^\d+\.", s):
            raise Hata(".NET SDK sürümü okunamadı. " + _kurma("dotnet"))
        if int(s.split(".")[0]) < 10:         # 8 ve 9 sürümlerinin desteği Kasım 2026'da bitti
            raise Hata(f".NET SDK {s} artık desteklenmiyor; 10 veya üstü gerekli. " + _kurma("dotnet"))
        degis["@@TFM@@"] = f"net{s.split('.')[0]}.0"
    for d in ("package.json", "public/index.html", "Site.csproj"):
        if (p / d).is_file():
            t = (p / d).read_text(encoding="utf-8")
            (p / d).write_text(re.sub(r"@@\w+@@", lambda m: degis[m[0]], t), encoding="utf-8")


def _agac(p: Path) -> str:
    out = []
    for d in sorted(p.rglob("*")):
        g = d.relative_to(p)
        if d.is_file() and not any(x in ATLA or x == "veri" for x in g.parts) and d.name not in (".env", ".gitignore", "__init__.py"):
            out.append("  " + g.as_posix())
    return "\n".join(out[:60])


def site_tanit(klasor: str, ad: str, port: int = 0, baslat: str = "", teknoloji: str = "ozel", hazirla: list | None = None, calistir: bool = False) -> str:
    """Hazır şablonu olmayan veya var olan projeyi tanıtır; istenirse hazırlık komutlarını çalıştırıp siteyi açar."""
    if isinstance(hazirla, str):
        hazirla = [hazirla]
    if hazirla:
        yeni = (calisma_klasoru().resolve() / klasor).resolve()
        if calisma_klasoru().resolve() not in yeni.parents:
            raise Hata("Proje, açık klasörün içinde bir alt klasörde olmalı.")
        yeni.mkdir(parents=True, exist_ok=True)
    p = proje_yolu(klasor)
    port = port_sayi(port) if port else bos_port(8000)
    teknoloji = teknoloji.strip().lower()
    if teknoloji == "ozel":
        if "{port}" not in baslat:
            raise Hata("baslat komutunda {port} geçmeli; isterseniz {host} de kullanılabilir. Örnek: npm run dev -- --host {host} --port {port}")
    elif teknoloji not in TEKNOLOJILER:
        raise Hata(f"teknoloji: ozel, {', '.join(TEKNOLOJILER)}")
    else:
        kontrol = {"django": "manage.py", "fastapi": "app/main.py", "flask": "app.py", "express": "sunucu.js", "statik": "public"}.get(teknoloji)
        if (kontrol and not (p / kontrol).exists()) or (teknoloji in NETLI and not list(p.glob("*.csproj"))):
            raise Hata(f"Bu klasör {teknoloji} şablonunun düzeninde değil ({kontrol or '*.csproj'} yok). baslat komutuyla teknoloji=ozel kullanın.")
        baslat = ""
    if calistir and not _calisan(p):
        port_iste(port)
    for komut in hazirla or []:
        calis(str(komut), p, sure=1500)
    k = {"ad": slug(ad), "teknoloji": teknoloji, "port": port, **({"baslat": baslat} if baslat else {})}
    kunye_yaz(p, k)
    d = durum_oku(p)
    d["onayli_komut"] = baslat
    durum_yaz(p, d)
    if calistir:
        return f"{p.name} hazır.\n" + _baslat(p, k)
    dolu = port_durumu(port)
    return f"{p.name} tanıtıldı, port {port}." + (f" Uyarı: port şu anda dolu: {dolu}." if dolu else "")


# ------------------------------------------------------------------ çalıştırma
def _komut(p: Path, k: dict, host: str, port: int, yayin: bool) -> tuple[list | str, dict]:
    t, py = k["teknoloji"], venv_python(p)
    if t in PYTHONLU and not py:
        kitaplik.venv_kur(p)
        kitaplik.pip_kur_ve_kilitle(p)
        py = venv_python(p)
    ek = {"HOST": host, "PORT": str(port), "GELISTIRME": "0" if yayin else "1"}
    if t == "fastapi":
        return [py, "-m", "uvicorn", "app.main:app", "--host", host, "--port", port] + ([] if yayin else ["--reload"]), ek
    if t == "flask":
        return [py, "-m", "waitress", f"--listen={host}:{port}", "app:app"] if yayin else \
            [py, "-m", "flask", "--app", "app", "run", "--host", host, "--port", port, "--reload"], ek
    if t == "django":
        if yayin:
            calis([py, "manage.py", "collectstatic", "--no-input"], p, ek=ek)
            return [py, "-m", "waitress", f"--listen={host}:{port}", "proje.wsgi:application"], ek
        return [py, "manage.py", "runserver", f"{host}:{port}"], ek
    if t == "express":
        if not (p / "node_modules").is_dir():
            calis([gerekli("npm"), "ci" if (p / "package-lock.json").exists() else "install", "--no-audit"], p)
        return [gerekli("node")] + ([] if yayin else ["--watch"]) + ["sunucu.js"], ek
    if t in NETLI:
        ek |= {"ASPNETCORE_URLS": f"http://{host}:{port}", "ASPNETCORE_ENVIRONMENT": "Production" if yayin else "Development",
               "DOTNET_WATCH_SUPPRESS_LAUNCH_BROWSER": "1", "DOTNET_WATCH_RESTART_ON_RUDE_EDIT": "1", "DOTNET_WATCH_SUPPRESS_EMOJIS": "1"}
        dn = gerekli("dotnet")
        return ([dn, "run", "-c", "Release", "--no-launch-profile"] if yayin else [dn, "watch", "--non-interactive", "run", "--no-launch-profile"]), ek
    if t == "statik":
        return [sys.executable, "-I", "-m", "http.server", port, "--bind", host, "--directory", p / "public"], ek
    ham = k.get("baslat") or ""
    if not ham or durum_oku(p).get("onayli_komut") != ham:
        raise Hata(f"Başlatma komutu bu bilgisayarda onaylanmamış: {ham or '(boş)'}. site_tanit ile yeniden tanıtın; kullanıcı komutu görüp onaylar.")
    return ham.replace("{port}", str(port)).replace("{host}", host), ek


def _calisan(p: Path) -> dict | None:
    s = durum_oku(p).get("surec")
    return s if s and surec_baslangici(s["pid"]) == s["bas"] else None


def _gunluk(p: Path, satir: int = 25) -> str:
    try:
        t = gunluk_yolu(p).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join(re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", t).strip().splitlines()[-satir:])


def ac(p: Path, k: dict, port: int, ag: bool = False, gunluk: Path | None = None, sure: int = 0) -> dict:
    """Sunucuyu başlatır ve yanıt verene dek bekler. {pid, bas, port, ag, durum} döndürür."""
    adres = ag_adresi() if ag else None
    komut, ek = _komut(p, k, "0.0.0.0" if ag else "127.0.0.1", port, yayin=ag)
    env = {**env_oku(p), **ek}
    if ag:
        env["IZINLI_ADRESLER"] = ",".join(filter(None, [env.get("IZINLI_ADRESLER", "localhost,127.0.0.1"), adres]))
    gunluk = gunluk or gunluk_yolu(p)
    kabuk = isinstance(komut, str)
    pid = arkada_baslat(komut if kabuk else [str(x) for x in komut], p, ortam(env), gunluk, kabuk)
    bas, son = surec_baslangici(pid), time.time() + (sure or (180 if k["teknoloji"] in (*NETLI, "ozel") else 60))
    durum = None
    while time.time() < son:
        if surec_baslangici(pid) != bas or bas is None:
            break
        if k["teknoloji"] in NETLI and gunluk.exists() and "Waiting for a file to change before restarting" in gunluk.read_text(encoding="utf-8", errors="replace"):
            break                                  # derleme hatası: beklemek sonucu değiştirmez
        if dinleyen_var(port):
            try:
                durum = yerel_getir(port, "/", 20)[0]
                break
            except (OSError, ValueError):
                pass
        time.sleep(0.3)
    if durum is None:
        agac_durdur(pid)
        t = gunluk.read_text(encoding="utf-8", errors="replace").strip() if gunluk.exists() else ""
        raise Hata("Sunucu açılmadı. Günlüğün sonu:\n" + ("\n".join(t.splitlines()[-30:]) or "(boş)"))
    if not ag:
        dis = adres or ag_adresi()
        if dis and dinleyen_var(port, dis, 1):
            agac_durdur(pid)
            raise Hata(f"Sunucu ağdaki diğer cihazlara da açıldı ({dis}:{port}), bu yüzden durduruldu. Başlatma komutunda adresi {{host}} ile 127.0.0.1'e bağlayın.")
    return {"pid": pid, "bas": bas, "port": port, "ag": ag, "durum": durum}


def _baslat(p: Path, k: dict, ag: bool = False, sure: int = 0) -> str:
    c = _calisan(p)
    if c and c["ag"] == ag and c["port"] == k["port"]:
        return f"Zaten çalışıyor: http://127.0.0.1:{c['port']}"
    if c:
        agac_durdur(c["pid"])
    port_iste(k["port"])
    s = ac(p, k, k["port"], ag, sure=sure)
    durum_yaz(p, {**durum_oku(p), "surec": s})
    uyari = "" if s["durum"] < 400 else f"\nAna sayfa {s['durum']} döndürdü. Günlük:\n{_gunluk(p)}"
    if ag:
        return (f"Ağa açıldı: http://{ag_adresi() or '<bu bilgisayarın adresi>'}:{k['port']}\nBu ağdaki herkes erişebilir; bağlantı şifresizdir (http). "
                f"Windows güvenlik duvarı izin isteyebilir. Kapatmak için site_durdur.{uyari}")
    return f"Çalışıyor: http://127.0.0.1:{k['port']} (yalnızca bu bilgisayardan açılır){uyari}"


def site_calistir(proje: str) -> str:
    """Siteyi yalnızca bu bilgisayardan erişilecek biçimde başlatır."""
    p = proje_yolu(proje)
    return _baslat(p, kunye_oku(p))


def site_aga_ac(proje: str) -> str:
    """Siteyi yerel ağdaki diğer cihazlara açar; hata ayıklama kapalı çalışır."""
    p = proje_yolu(proje)
    return _baslat(p, kunye_oku(p), ag=True)


def site_durdur(proje: str) -> str:
    """Çalışan siteyi durdurur."""
    p = proje_yolu(proje)
    c = _calisan(p)
    d = durum_oku(p)
    d.pop("surec", None)
    durum_yaz(p, d)
    if not c:
        return "Site zaten çalışmıyor."
    agac_durdur(c["pid"])
    for _ in range(40):
        if not dinleyen_var(c["port"]):
            return "Durduruldu."
        time.sleep(0.25)
    raise Hata(f"{c['port']} portu hâlâ açık. Süreç durdurulamadı (PID {c['pid']}).")


def site_durum(proje: str = "") -> str:
    """Projelerin çalışma durumunu ve günlüğünü gösterir."""
    if not proje:
        satir = []
        for p in projeler():
            try:
                k = kunye_oku(p)
            except (Hata, ValueError) as e:
                satir.append(f"- {p.name}: {e}")
                continue
            c = _calisan(p)
            satir.append(f"- {p.name} ({k['teknoloji']}, port {k['port']}): "
                         + (f"çalışıyor, http://127.0.0.1:{c['port']}" + (", ağa açık" if c["ag"] else "") if c else "kapalı"))
        return "\n".join(satir) or "Bu klasörde kurulu site yok."
    p = proje_yolu(proje)
    k, c = kunye_oku(p), _calisan(p)
    return f"{k['ad']}: {'çalışıyor, port ' + str(c['port']) if c else 'kapalı'}\nGünlüğün sonu:\n{_gunluk(p, 40) or '(boş)'}"


def site_onizle(proje: str, yol: str = "/", tarayicida_ac: bool = False, genislik: int = 1280) -> str:
    """Sayfayı denetler, ekran görüntüsünü alır, istenirse tarayıcıda açar."""
    p = proje_yolu(proje)
    k, c = kunye_oku(p), _calisan(p)
    if not c:
        raise Hata("Site çalışmıyor. Önce site_calistir.")
    durum, tur, govde = yerel_getir(c["port"], yol, 30)
    adres = f"http://127.0.0.1:{c['port']}{yol}"
    m = re.search(r"<title[^>]*>(.*?)</title>", govde, re.S | re.I)
    s = [f"{adres}: {durum} {tur}" + (f", başlık: {html.unescape(m[1]).strip()}" if m else "")]
    if durum >= 400:
        s.append("Günlük:\n" + _gunluk(p))
    if tarayicida_ac:
        s.append("Tarayıcıda açıldı." if webbrowser.open(adres) else "Tarayıcı açılamadı; adresi elle açın.")
    t = tarayici()
    if t and "html" in tur:
        hedef = cikti_yolu(f"{k['ad']}-onizleme", "png")
        g = max(320, min(int(genislik), 2560))
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as gec:
            calis([t, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--mute-audio", f"--user-data-dir={gec}",
                   f"--window-size={g},{900 if g > 700 else 844}", "--virtual-time-budget=4000", f"--screenshot={hedef}", adres], p, sure=60, hata_ver=False)
        s.append(f"Ekran görüntüsü: {hedef}" if hedef.exists() else "Ekran görüntüsü alınamadı.")
    return "\n".join(s)
