"""Matematik ve etkileşimli grafik skill'inin araçları.

Bütün hesap ve çizimler süre sınırı olan ayrı süreçlerde çalışır. Ağ kullanan tek araç wolfram_sor'dur.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from evren_sdk import ayar, cikti_yolu

BURASI = Path(__file__).resolve().parent
SABLON = BURASI.parent / "sablon"
WIN = os.name == "nt"


# ------------------------------------------------------------------ süreç yardımcıları
def _ortam(**ek) -> dict:
    """Alt süreç, anahtar ve parola taşıyan ortam değişkenlerini görmez."""
    e = {k: v for k, v in os.environ.items() if not re.search(r"KEY|TOKEN|SECRET|PASS|PAROLA|ANAHTAR|CREDENTIAL", k, re.I)}
    for k in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP", "NODE_OPTIONS", "ELECTRON_RUN_AS_NODE"):
        e.pop(k, None)
    return {**e, "MPLBACKEND": "Agg", **ek}


def _kos(komut: list, istek: dict, sure: float, ortam: dict | None = None, cwd: str | None = None) -> dict:
    p = subprocess.Popen([str(k) for k in komut], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ortam or _ortam(), cwd=cwd or tempfile.gettempdir(), creationflags=0x08000000 if WIN else 0)
    try:
        out, err = p.communicate(json.dumps(istek, ensure_ascii=False).encode("utf-8"), timeout=sure)
    except subprocess.TimeoutExpired:
        if WIN:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=0x08000000)
        p.kill()
        p.communicate()
        raise RuntimeError(f"İşlem {sure:g} saniyede bitmedi ve durduruldu. Soruyu sadeleştirin veya skill ayarından süreyi artırın.") from None
    h = err.decode("utf-8", "replace").strip()
    if (m := re.search(r"ModuleNotFoundError: No module named '([\w.]+)'", h)):
        raise ModuleNotFoundError(f"No module named '{m[1]}'", name=m[1])
    try:
        y = json.loads(out.decode("utf-8"))
    except ValueError:
        raise RuntimeError(f"İşlem beklenmedik biçimde kapandı (kod {p.returncode}): {h[-600:]}") from None
    if h and "Traceback" not in h:
        print(h[-1500:])
    return y


def _python(betik: str, istek: dict, sure: float, cwd: str | None = None) -> dict:
    yollar = [str(BURASI), *[p for p in sys.path if p and p != str(BURASI)]]
    return _kos([sys.executable, "-I", "-B", "-X", "utf8", BURASI / betik], {**istek, "yollar": yollar}, sure, cwd=cwd)


def _sure(varsayilan: float = 60) -> float:
    try:
        return min(900.0, max(5.0, float(str(ayar("SURE_SINIRI", varsayilan)).replace(",", "."))))
    except ValueError:
        return varsayilan


def _dugum() -> tuple[list, dict] | None:
    """JavaScript çalıştırabilecek program: kurulu Node veya NogAi Studio'nun kendisi (Node kipinde)."""
    if y := shutil.which("node"):
        return [y], _ortam()
    py = Path(sys.executable).resolve()             # Windows: python/python.exe, Linux ve Mac: python/bin/python3.13
    kok = py.parent.parent if WIN else py.parents[2]
    for ad in ("NogAi Studio.exe",) if WIN else ("nogai-studio", "../MacOS/NogAi Studio"):
        if (kok / ad).is_file():
            return [str((kok / ad).resolve())], _ortam(ELECTRON_RUN_AS_NODE="1")
    return None


def _js(istek: dict, sure: float) -> dict | None:
    """Node yoksa veya çalışmazsa None; o durumda iş sayfanın içinde yapılır."""
    if not (d := _dugum()):
        return None
    try:
        return _kos([*d[0], SABLON / "node_kos.js"], istek, sure, d[1])
    except (RuntimeError, OSError) as e:
        if "bitmedi" in str(e):
            raise
        return None


def _sonuc(y: dict) -> str:
    if not y.get("ok"):
        raise ValueError(y.get("hata") or "Bilinmeyen hata")
    return y["sonuc"]


def _temiz(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "", [], {})}


# ------------------------------------------------------------------ hesap
def hesapla(islem: str, ifade, degisken: str = "", aralik: list | None = None, nokta: str = "", yon: str = "", mertebe: int = 0, adimlar: bool = False, degerler: dict | None = None,
            kosullar: list | None = None, bilinmeyen: str = "", ikinci: str = "", matris_islemi: str = "") -> str:
    """Sembolik matematik (SymPy). Sonucu mümkünse ikinci yolla doğrular."""
    b = time.perf_counter()
    a = _temiz(dict(islem=islem, ifade=ifade, degisken=degisken, aralik=aralik, nokta=str(nokta), yon=yon, mertebe=mertebe, adimlar=adimlar, degerler=degerler, kosullar=kosullar, bilinmeyen=bilinmeyen, ikinci=ikinci, matris_islemi=matris_islemi))
    if "ifade" not in a:
        raise ValueError("ifade boş.")
    return _sonuc(_python("hesap.py", {"is": "hesapla", "args": a}, _sure())) + f"\nSüre: {time.perf_counter() - b:.1f} sn"


def istatistik_hesapla(islem: str, veri=None, veri2=None, dagilim: str = "", parametreler: dict | None = None, alt=None, ust=None, deger=None, olasilik=None, derece: int = 1) -> str:
    """Elle verilen kısa sayı listeleri ve olasılık dağılımları (SciPy)."""
    a = {k: v for k, v in dict(islem=islem, veri=veri, veri2=veri2, dagilim=dagilim, parametreler=parametreler, alt=alt, ust=ust, deger=deger, olasilik=olasilik, derece=derece).items() if v is not None}
    return _sonuc(_python("hesap.py", {"is": "istatistik", "args": a}, _sure()))


def birim_cevir(deger, kaynak: str, hedef: str) -> str:
    """Birim dönüşümü (Pint)."""
    return _sonuc(_python("hesap.py", {"is": "birim", "args": {"deger": deger, "kaynak": kaynak, "hedef": hedef}}, _sure()))


# ------------------------------------------------------------------ grafik
def grafik_olustur(tur: str, ifadeler: list | None = None, veri: list | None = None, aralik_x: list | None = None, aralik_y: list | None = None, aralik_t: list | None = None, kaydiricilar: dict | None = None, cikti: str = "otomatik",
                   baslik: str = "", x_adi: str = "", y_adi: str = "", z_adi: str = "", noktalar: list | None = None, alan: list | None = None, bicim: str = "png", genislik: float = 6.5, yukseklik: float = 4.2, dil: str = "tr", dosya_adi: str = "") -> str:
    """Fonksiyon veya kısa veri grafiği; durağan ve etkileşimli yol arasında kendisi seçer."""
    ad = dosya_adi or baslik or f"grafik-{tur}"
    if bicim not in ("png", "svg", "pdf"):
        raise ValueError("bicim: png, svg veya pdf")
    a = _temiz(dict(tur=tur, ifadeler=ifadeler, veri=veri, aralik_x=aralik_x, aralik_y=aralik_y, aralik_t=aralik_t, kaydiricilar=kaydiricilar, cikti=cikti, baslik=baslik, x_adi=x_adi, y_adi=y_adi, z_adi=z_adi, noktalar=noktalar, alan=alan, genislik=genislik, yukseklik=yukseklik, dil=dil))
    return _sonuc(_python("cizim.py", {"args": {**a, "yol_duragan": str(cikti_yolu(ad, bicim)), "yol_html": str(cikti_yolu(ad, "html"))}}, _sure()))


AG_MODUL = {"subprocess", "socket", "urllib", "http", "requests", "httpx", "ftplib", "smtplib", "ctypes", "winreg", "webbrowser", "multiprocessing", "shutil", "importlib", "pip", "asyncio", "socketserver", "telnetlib", "pty"}


def python_ciz(kod: str, dosya_adi: str = "", bicim: str = "png") -> str:
    """Matplotlib kodunu kullanıcı onayından sonra ayrı süreçte çalıştırır; kodu ve şekli kaydeder."""
    kod = re.sub(r"^\s*```(?:python)?\s*\n|\n```\s*$", "", kod.replace("\r\n", "\n")) + "\n"
    if bicim not in ("png", "svg", "pdf"):
        raise ValueError("bicim: png, svg veya pdf")
    try:
        agac = ast.parse(kod)
    except SyntaxError as e:
        raise ValueError(f"Kodda yazım hatası, {e.lineno}. satır: {e.msg}") from None
    for n in ast.walk(agac):
        adlar = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) else []
        if kotu := next((a for a in adlar if a.split(".")[0] in AG_MODUL), None):
            raise ValueError(f"{n.lineno}. satır: çizim kodunda '{kotu}' kullanılamaz (ağ ve sistem işleri kapalı).")
    yol = cikti_yolu(dosya_adi or "cizim", "py")
    yol.write_text(kod, encoding="utf-8")
    b = time.perf_counter()
    y = _python("kos_py.py", {"kod_yolu": str(yol), "kok": str(cikti_yolu(yol.stem, bicim).with_suffix("")), "bicim": bicim}, _sure(120), cwd=str(yol.parent))
    if not y["ok"]:
        raise ValueError(f"{y['hata']}\nKod: {yol}")
    return f"Çalıştı ({time.perf_counter() - b:.1f} sn).\nKod: {yol}\n" + ("Şekil: " + ", ".join(y["dosyalar"]) if y["dosyalar"] else "Kod açık bir Matplotlib şekli bırakmadı; plt.close çağırmayın.")


def _dot_metni(s: str) -> str:
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def ag_ciz(dot: str = "", kenarlar: list | None = None, yerlesim: str = "dot", yon: str = "TB", baslik: str = "", dosya_adi: str = "") -> str:
    """Düğüm ve bağlantılardan oluşan ağı Graphviz (Viz.js) ile yerleştirir."""
    from sayfa import sayfa
    if yerlesim not in ("dot", "neato", "fdp", "sfdp", "circo", "twopi"):
        raise ValueError("yerlesim: dot, neato, fdp, sfdp, circo, twopi")
    if yon not in ("TB", "LR", "BT", "RL"):
        raise ValueError("yon: TB, LR, BT, RL")
    bas = f'graph [rankdir={yon}, bgcolor="transparent", fontname="Arial", fontsize=12, color="#9aa1ad", fontcolor="#191919", overlap=false, splines=true, nodesep=0.35];\nnode [shape=box, style="rounded,filled", fillcolor="#e6eefb", color="#2b63c9", fontcolor="#191919", fontname="Arial", fontsize=12, margin="0.16,0.08"];\nedge [color="#5f6673", fontcolor="#5f6673", fontname="Arial", fontsize=11, arrowsize=0.75];\n'
    if dot.strip():
        dot = re.sub(r"^\s*```(?:dot|graphviz)?\s*\n|\n```\s*$", "", dot)
        if not (m := re.match(r"(?:\s|/\*.*?\*/|//[^\n]*\n|#[^\n]*\n)*(?:strict\s+)?(?:di)?graph\b[^{]*\{", dot, re.I | re.S)):
            raise ValueError("dot metni 'digraph { ... }' veya 'graph { ... }' biçiminde olmalı.")
        dot = dot[:m.end()] + "\n" + bas + dot[m.end():]
    elif kenarlar:
        l, yonlu = [], any("->" in str(k) for k in kenarlar)
        for k in kenarlar:
            m = re.match(r"^\s*(.+?)\s*(?:->|--)\s*(.+?)(?:\s*:\s*(.+))?\s*$", str(k))
            if not m:
                l.append(_dot_metni(str(k).strip()) + ";")
                continue
            l.append(f"{_dot_metni(m[1])} {'->' if yonlu else '--'} {_dot_metni(m[2])}" + (f" [label={_dot_metni(f' {m[3]} ')}]" if m[3] else "") + ";")
        dot = f"{'di' if yonlu else ''}graph {{\n{bas}" + "\n".join(l) + "\n}"
    else:
        raise ValueError("dot veya kenarlar verin.")
    if len(dot) > 400_000:
        raise ValueError("Şema çok büyük.")
    b = time.perf_counter()
    y = _js({"is": "dot", "dot": dot, "motor": yerlesim}, _sure())
    if y and not y["ok"]:
        raise ValueError(f"DOT hatası: {y['hata']}")
    ad, out = dosya_adi or baslik or "ag-semasi", []
    yol = cikti_yolu(ad, "html")
    if y:
        svg = re.sub(r"""\s(?:xlink:)?href=(["'])(?!https?:|#).*?\1""", "", y["svg"], flags=re.I | re.S)
        s = cikti_yolu(ad, "svg")
        s.write_text(svg, encoding="utf-8")
        yol.write_text(sayfa(baslik or "Ağ şeması", {"svg": svg}, ["d3.min.js", "@ag.js"], css="ag.css"), encoding="utf-8")
        out.append(f"SVG: {s}")
        # Yazı genişliği uyarıları (Türkçe harfler ortalama genişlikle ölçülür) kullanıcıya bir şey söylemez.
        if u := "; ".join(h for h in y["hata"].split("; ") if not re.search(r"no value for width|hard-coded metrics", h)):
            out.append(f"Graphviz uyarısı: {u}")
    else:
        yol.write_text(sayfa(baslik or "Ağ şeması", {"dot": dot, "motor": yerlesim}, ["d3.min.js", "viz-global.js", "@ag.js"], css="ag.css", wasm=True), encoding="utf-8")
        out.append("Yerleşim sayfa açılınca hesaplanacak; DOT yazımı burada denetlenemedi.")
    return "\n".join([f"Etkileşimli şema (Viz.js, {time.perf_counter() - b:.1f} sn): {yol}", *out, "Tarayıcıda açılır, internet gerektirmez."])


def ozel_gorsel(kod: str, kutuphane: str = "d3", veri=None, baslik: str = "", dosya_adi: str = "") -> str:
    """D3 veya Three.js ile yazılmış özel görseli tek dosyalık sayfaya koyar."""
    from sayfa import sayfa
    if kutuphane not in ("d3", "three"):
        raise ValueError("kutuphane: d3 veya three")
    kod = re.sub(r"^\s*```(?:js|javascript)?\s*\n|\n```\s*$", "", kod.replace("\r\n", "\n"))
    if re.search(r"^\s*import\s|\brequire\s*\(|<script", kod, re.M):
        raise ValueError("import, require ve <script> yazmayın; d3 veya THREE ile EKLENTI sayfada hazır.")
    d = _js({"is": "denetle", "kod": kod}, 20)
    if d and not d["ok"]:
        raise ValueError(f"JavaScript yazım hatası: {d['hata']}")
    if isinstance(veri, str):
        try:
            veri = json.loads(veri)
        except ValueError:
            pass
    son = "(async () => {\nconst KOK = document.getElementById('kok'), veri = VERI.veri;\n" + kod + "\n})();"
    yol = cikti_yolu(dosya_adi or baslik or "gorsel", "html")
    yol.write_text(sayfa(baslik or "Görsel", {"veri": veri}, ["d3.min.js" if kutuphane == "d3" else "three.min.js"], css="grafik.css", son_kod=son), encoding="utf-8")
    return f"Görsel: {yol}\n" + ("JavaScript yazımı denetlendi, sayfa çalıştırılmadı." if d else "Kod burada denetlenemedi.") + " Tarayıcıda açılır; hata olursa sayfanın üstünde yazar."


# ------------------------------------------------------------------ kod adımlayıcı
def _sikistir(iz: dict) -> dict:
    """Aynı çerçeveler bir kez yazılır; sayfa küçülür."""
    havuz: dict[str, int] = {}
    for a in iz["adimlar"]:
        a["yigin"] = [havuz.setdefault(json.dumps(c, ensure_ascii=False), len(havuz)) for c in a["yigin"]]
    iz["cerceveler"] = [json.loads(k) for k in havuz]
    return iz


def kod_adimla(kod: str, dil: str = "", girdiler: list | None = None, en_cok_adim: int = 600, baslik: str = "", dosya_adi: str = "") -> str:
    """Kodu adım adım çalıştırır; yığın, değişken ve görev kuyruklarını gösteren sayfa üretir."""
    from sayfa import sayfa
    kod = re.sub(r"^\s*```\w*\s*\n|\n```\s*$", "", kod.replace("\r\n", "\n")).rstrip() + "\n"
    dil = {"js": "javascript", "py": "python"}.get(dil.lower(), dil.lower()) or ("javascript" if re.search(r"\b(const|let|var|function)\s|=>|console\.log", kod) else "python")
    if dil not in ("python", "javascript"):
        raise ValueError("dil: python veya javascript")
    if len(kod) > 20_000:
        raise ValueError("Kod çok uzun; en çok 20.000 karakterlik örnek verin.")
    n = min(2000, max(50, int(en_cok_adim)))
    if dil == "python":
        iz = _python("izle_py.py", {"kod": kod, "enCokAdim": n, "sure": 10, "girdiler": girdiler or []}, 25)
    else:
        iz = _js({"is": "adimla", "kod": kod, "enCokAdim": n}, 25)
    if iz and "adimlar" not in iz:
        iz = None
    baslik = baslik or ("Python" if dil == "python" else "JavaScript") + " kodu adım adım"
    yol = cikti_yolu(dosya_adi or baslik, "html")
    if iz and iz["hata"] and not iz["adimlar"]:
        h = iz["hata"]
        raise ValueError((f"{h['satir']}. satır: " if h["satir"] and "satır" not in h["metin"] else "") + h["metin"])
    veri = {"dil_kod": dil, "kod": kod, "enCokAdim": n, "iz": _sikistir(iz) if iz else None}
    yol.write_text(sayfa(baslik, veri, ["@adimlayici.js"] if dil == "python" else ["acorn.js", "@yorumlayici.js", "@adimlayici.js"], css="adimlayici.css"), encoding="utf-8")
    out = [f"Adım adım sayfa: {yol}"]
    if iz:
        k = "\n".join(s["metin"] for s in iz["konsol"])
        out.append(f"{len(iz['adimlar'])} adım kaydedildi.")
        if iz["hata"]:
            out.append(f"Kod hata verdi: {iz['hata']['metin']}" + (f" ({iz['hata']['satir']}. satır)" if iz["hata"]["satir"] else ""))
        if iz["kesildi"]:
            out.append(iz["kesildi"])
        out.append("Konsol çıktısı:\n" + (k if len(k) < 3000 else k[:3000] + "\n…") if k else "Konsola bir şey yazılmadı.")
    else:
        out.append("Node bulunamadı; kod sayfa açılınca tarayıcıda çalışacak. Konsol çıktısını burada göremiyorum.")
    return "\n".join(out)


# ------------------------------------------------------------------ Wolfram|Alpha (isteğe bağlı)
WOLFRAM = "https://www.wolframalpha.com/api/v1/llm-api"


def wolfram_sor(soru: str, en_cok_karakter: int = 3000) -> str:
    """Kullanıcının kendi AppID'siyle resmi Wolfram|Alpha LLM API'sine sorar."""
    anahtar = str(ayar("WOLFRAM_APPID", "-")).strip()
    if anahtar in ("", "-"):
        return "Wolfram|Alpha AppID girilmemiş. İsteğe bağlıdır: https://developer.wolframalpha.com adresinden alınıp Ayarlar > Skill'ler > Matematik ve grafik bölümüne yazılır. Hesap için hesapla aracını kullan; o internetsiz çalışır."
    u = WOLFRAM + "?" + urllib.parse.urlencode({"input": soru, "maxchars": max(500, min(6800, int(en_cok_karakter)))})
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": f"Bearer {anahtar}"}), timeout=40) as r:
            return "Kaynak: Wolfram|Alpha\n" + r.read(200_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        g = e.read(2000).decode("utf-8", "replace").replace(anahtar, "***")
        raise RuntimeError({501: "Wolfram|Alpha soruyu anlamadı. İngilizce ve kısa yazmayı deneyin. ", 403: "Wolfram|Alpha AppID'yi kabul etmedi. "}.get(e.code, f"Wolfram|Alpha {e.code} döndürdü. ") + g[:500]) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Wolfram|Alpha'ya ulaşılamadı: {e.reason}") from None
