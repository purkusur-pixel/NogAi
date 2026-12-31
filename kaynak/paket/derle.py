"""NogAi Studio'yu VSCodium tabanından derler.

derle.py --taban <VSCodium klasörü> --dil <vscode-language-pack-tr> --cikti <klasör>
         [--python <Python klasörü> --tekerler <whl klasörü> --rag <RAG-Anything whl klasörü> --resedit <npm klasörü, yalnızca Windows>]
Platform tabandan anlaşılır: "VSCodium.exe" Windows, "VSCodium.app" Mac, "codium" Linux. --python verilmezse Linux'ta denenecek bir kopya çıkar.
Paketleme: Windows win_paket.py (kurulum.nsi), Linux deb_yap.py, Mac mac_yap.py. Linux ve Mac için Python: python-build-standalone "install_only_stripped".
"""
import argparse, base64, datetime, hashlib, io, json, plistlib, re, shutil, subprocess, sys, zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SURUM = re.search(r'"version":"([\d.]+)"', (KOK / "paket/paket_yaz.py").read_text(encoding="utf8"))[1]
AD = "NogAi Studio"
ESKI_AD = "Evren Studio"      # 1.15.0 ve öncesi; ayar klasörü bu adla duruyorsa kullanılmaya devam eder
oku = lambda f: json.loads(f.read_text(encoding="utf8"))
yaz = lambda f, d: f.write_text(json.dumps(d, ensure_ascii=False, indent="\t"), encoding="utf8")
marka = lambda t: re.sub(r"VSCodium|Visual Studio Code|VS ?Code", AD, t)


def turkce(app, dil):
    """Çekirdek ve yerleşik eklenti metinlerini Türkçeye çevirir; çevirisi olmayan metin İngilizce kalır."""
    ceviri = oku(dil / "translations/main.i18n.json")["contents"]
    metin, yeni, i, n = oku(app / "out/nls.messages.json"), [], 0, 0
    yer = lambda t: sorted(re.findall(r"\{\d+\}", t))
    for modul, anahtarlar in oku(app / "out/nls.keys.json"):
        for a in anahtarlar:
            t = ceviri.get(modul, {}).get(a)
            # Yer tutucusu kaynakla uyuşmayan çeviri kullanılmaz; eksik veri gösterir.
            uygun = isinstance(t, str) and t and set(yer(t)) == set(yer(metin[i]))
            yeni.append(marka(t if uygun else metin[i])); n += uygun; i += 1
    assert len(yeni) == len(metin)
    (app / "out/nls.messages.json").write_text(json.dumps(yeni, ensure_ascii=False), encoding="utf8")
    for ek in (app / "extensions").iterdir():
        p, nls = ek / "package.json", ek / "package.nls.json"
        if not (p.exists() and nls.exists()): continue
        d = oku(p); f = dil / f"translations/extensions/{d['publisher']}.{d['name']}.i18n.json"
        if not f.exists(): continue
        c, kaynak = oku(f)["contents"].get("package", {}), oku(nls)
        for k, v in kaynak.items():
            if isinstance(c.get(k), str): kaynak[k] = marka(c[k])
        yaz(nls, kaynak)
    print(f"Türkçe: {n}/{len(metin)} metin")


def urun(app):
    f = app / "product.json"; d = oku(f)
    d.update(nameShort=AD, nameLong=AD, applicationName="nogai", dataFolderName=".evren-studio", sharedDataFolderName=".evren-studio-shared",
             win32MutexName="nogaistudio", win32DirName=AD, win32NameVersion=AD, win32RegValueName="NogAiStudio", win32AppUserModelId="NogAi.NogAiStudio", win32ShellNameShort="&NogAi Studio",
             win32x64AppId="{{6F0E9B52-8C1D-4B8E-9C57-2C5D3A6E41B7}", win32x64UserAppId="{{B1C7D9A4-52E3-4E0B-8F6A-7D1E90C2A853}", win32TunnelServiceMutex="nogaistudio-tunnelservice", win32TunnelMutex="nogaistudio-tunnel",
             tunnelApplicationName="nogai-tunnel", linuxIconName="nogai-studio", linuxDesktopName="nogai-studio", urlProtocol="nogai-studio", darwinBundleIdentifier="tr.nogai.studio")
    # Hazır eklenti listesi sürüm, tarih ve commit'e göre önbelleğe alınır; tarih değişmezse güncellemeden sonra eski sürüm görünür.
    d["date"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Güncelleme ve sorun bildirimi VSCodium'a gitmesin.
    for k in ("updateUrl", "downloadUrl", "reportIssueUrl", "requestFeatureUrl", "releaseNotesUrl", "twitterUrl", "introductoryVideosUrl", "tipsAndTricksUrl", "voiceWsUrl", "win32ContextMenu"): d.pop(k, None)
    yaz(f, d)
    p = app / "package.json"; d = oku(p); d["name"] = AD; d["author"] = {"name": AD}; yaz(p, d)


def varsayilanlar(app):
    """Eklentideki varsayılan ayarları çekirdeğe gömer ve kod düzenini kaldırır; ilk açılışta eklenti yüklenmeden ajan düzeni gelir."""
    def degis(t, desen, yeni, adet=1):
        t, n = re.subn(desen, yeni, t)
        assert n == adet, f"VSCodium çekirdeği değişmiş ({n} yer): {desen[:60]}"
        return t
    f = app / "out/vs/workbench/workbench.desktop.main.js"; t = f.read_text(encoding="utf8")
    # Yan çubuklar (dosya gezgini, Git, arama, eklentiler) hiçbir komutla açılmaz. Anahtar adı değişir ki eski sürümde açık kalmış düzen okunmasın.
    t = degis(t, r'"sideBar\.hidden",1,1,!1\)', '"evren.sideBar.hidden",1,1,!0)')
    t = degis(t, r'"auxiliaryBar\.hidden",1,1,!0\)', '"evren.auxiliaryBar.hidden",1,1,!0)')
    t = degis(t, r"(\w+\.SIDEBAR_HIDDEN\.defaultValue=)\w+===1\|\|\w+===!0", r"\1!0")
    t = degis(t, r"(\w+\.AUXILIARYBAR_HIDDEN\.defaultValue=\(\(\)=>\{)", r"\1return!0;")
    t = degis(t, r"(setSideBarHidden\((\w+)\)\{)(?=if)", r"\1\2=!0;")
    t = degis(t, r"(setAuxiliaryBarHidden\((\w+),\w+\)\{)(?=if)", r"\1\2=!0;")
    d = oku(KOK / "extension/package.json")["contributes"]["configurationDefaults"]
    t, n = re.subn(r"(\w)\.options\?\.configurationDefaults&&(this\.configurationRegistry\.registerDefaultConfigurations\(\[\{overrides:)\1\.options\.configurationDefaults", lambda m: m[2] + json.dumps(d), t)
    assert n == 1, "VSCodium çekirdeği değişmiş; varsayilanlar() güncellenmeli"
    f.write_text(t, encoding="utf8")
    # Alt bölmede yalnızca terminal kalır: Sorunlar, Çıktı ve Hata ayıklama sekmeleri görünmez.
    c = app / "out/vs/workbench/workbench.desktop.main.css"; c.write_text(c.read_text(encoding="utf8") + "\n.monaco-workbench .part.panel>.title>.composite-bar-container{visibility:hidden}\n"
        # Yanda dosya açıkken ajan ekranının üstünde sekme yazısı görünmez.
        '.monaco-workbench .tab[data-resource-name^="webview-evren."]{visibility:hidden}.monaco-workbench .editor-group-container:has(.tab[data-resource-name^="webview-evren."])>.title{--tabs-border-bottom-color:transparent!important}.monaco-workbench .editor-group-container:has(.tab[data-resource-name^="webview-evren."])>.title .editor-actions{display:none}\n', encoding="utf8")
    # Pencere ilk andan başlayarak uygulamanın renginde açılır, ajan ekranı hazır olana kadar örtü durur.
    w = app / "out/vs/code/electron-browser/workbench/workbench.js"; t = w.read_text(encoding="utf8")
    t = degis(t, r"function (\w+)\((\w+)\)\{let (\w+)=\2\.partsSplash;", r"function \1(\2){evrenOrtu(\2);if(\2.partsSplash)\2.partsSplash.layoutInfo=void 0;let \3=\2.partsSplash;")
    w.write_text((KOK / "paket/ortu.js").read_text(encoding="utf8") + t, encoding="utf8")
    m = app / "out/mainImpl.js"; t = m.read_text(encoding="utf8")
    m.write_text(degis(t, r'="#FFFFFF",(\w+)="#1F1F1F",', r'="#0C0D0F",\1="#0C0D0F",'), encoding="utf8")
    # Kullanıcının eski adla duran ayarları, anahtarları ve sohbetleri kaybolmasın: o klasör varsa yenisi açılmaz.
    sec = f"""((d,a)=>{{const f=process.getBuiltinModule("fs"),p=process.getBuiltinModule("path"),v=x=>f.existsSync(p.join(d,x,"User"));return a==={json.dumps(AD)}&&!v(a)&&v({json.dumps(ESKI_AD)})?{json.dumps(ESKI_AD)}:a}})"""
    n = 0
    for f in (app / "out").rglob("*.js"):
        t = f.read_text(encoding="utf8")
        if "VSCODE_APPDATA" not in t: continue
        f.write_text(degis(t, r'(default:throw new Error\("Platform not supported"\)\}return \w+\()(\w+),(\w+)\)\}', lambda m: f"{m[1]}{m[2]},{sec}({m[2]},{m[3]}))}}"), encoding="utf8"); n += 1
    assert n >= 2, "ayar klasörünü seçen kod bulunamadı"
    p = app / "product.json"; u = oku(p)
    for ad in u.get("checksums", {}): u["checksums"][ad] = base64.b64encode(hashlib.sha256((app / "out" / ad).read_bytes()).digest()).decode().rstrip("=")
    yaz(p, u)


def simgeler(app, gecici):
    subprocess.run([sys.executable, str(KOK / "paket/simge_yaz.py"), str(KOK / "extension/media/logo.svg"), str(gecici)], check=True)
    for y in ("out/media/code-icon.svg", "out/vs/workbench/browser/media/code-icon.svg", "out/media/vscode-icon.svg"):
        if (app / y).exists(): shutil.copy(gecici / "logo.svg", app / y)
    for x in ("dark", "light", "hcDark", "hcLight"): shutil.copy(gecici / f"letterpress-{x}.svg", app / f"out/media/letterpress-{x}.svg")
    w = app / "resources/win32"
    if w.exists():
        for x in ("code_150x150.png", "code_70x70.png"): shutil.copy(gecici / x, w / x)
        shutil.copy(gecici / "evren.ico", w / "code.ico")
    l = app / "resources/linux/code.png"
    if l.exists(): shutil.copy(gecici / "evren.png", l)


# Kurulum dosyası 2 GB'lık açılmış boyutu aşamaz; çalışırken kullanılmayan denemeler ve OpenCV'nin video eklentisi alınmaz.
GEREKSIZ = re.compile(r"(pandas|sympy|sklearn|scipy|statsmodels|networkx|matplotlib)/(.+/)?tests/|cv2/opencv_videoio_ffmpeg|torch/(include|share)/|.*\.(lib|pdb|a)$")
ATLA = ("__pycache__", "include", "libs", "test", "idlelib", "turtledemo")


def tekerleri_ac(klasor, sp):
    """Tekerleri açar; .data yalnızca konsol betikleri içerdiği için atlanır. mineru komutlarının listesini döndürür."""
    komutlar = {}
    for t in sorted(Path(klasor).glob("*.whl")):
        with zipfile.ZipFile(t) as z:
            for b in z.infolist():
                n = b.filename
                if ".data/" in n or n.startswith(("/", "..")) or GEREKSIZ.match(n): continue
                h = z.extract(b, sp)
                if b.external_attr >> 16 & 0o111 and not b.is_dir(): Path(h).chmod(0o755)
                if t.name.startswith("mineru-3") and n.endswith("entry_points.txt"): komutlar = dict(re.findall(r"^(mineru[\w-]*)\s*=\s*(\S+)", z.read(n).decode(), re.M))
    return komutlar


def windows(k, a, gecici):
    subprocess.run(["node", str(KOK / "paket/exe_isle.mjs"), a.resedit, str(k / "VSCodium.exe"), str(k / f"{AD}.exe"), str(gecici / "evren.ico"), oku(k / "resources/app/package.json")["version"]], check=True)
    (k / "VSCodium.exe").unlink(); (k / "bin/codium-tunnel.exe").unlink(missing_ok=True); (k / "bin/codium").unlink()
    c = k / "bin/codium.cmd"; (k / "bin/nogai.cmd").write_text(c.read_text().replace("VSCodium.exe", f"{AD}.exe"), newline="\r\n"); c.unlink()
    m = k / "VSCodium.VisualElementsManifest.xml"; (k / f"{AD}.VisualElementsManifest.xml").write_text(m.read_text().replace("VSCodium", AD)); m.unlink()
    shutil.rmtree(k / "policies", ignore_errors=True)
    for f in (k / "locales").glob("*.pak"):
        if f.stem not in ("tr", "en-US"): f.unlink()
    py = k / "python"; shutil.copytree(a.python, py, ignore=shutil.ignore_patterns(*ATLA))
    tekerleri_ac(a.tekerler, py / "Lib/site-packages")


def tasinabilir_python(kok, a):
    """Linux ve Mac: python/ (skill'ler) ve rag/ (RAG-Anything) klasörleri. Intel Mac'te PyTorch yayımlanmadığı için rag/ yoktur."""
    py = kok / "python"; shutil.copytree(a.python, py, symlinks=True, ignore=shutil.ignore_patterns(*ATLA, "pkgconfig"))
    tekerleri_ac(a.tekerler, py / "lib/python3.13/site-packages")
    if not a.rag: return
    h = kok / "rag"; shutil.copytree(a.python, h, symlinks=True, ignore=shutil.ignore_patterns(*ATLA, "pkgconfig", "tkinter", "itcl4*", "tcl9*", "tk9*", "thread3*", "libtcl9*"))
    komutlar = tekerleri_ac(a.rag, h / "lib/python3.13/site-packages"); assert komutlar
    for ad, hedef in komutlar.items():
        m, f = hedef.split(":"); b = h / "bin" / ad
        b.write_text(f"""#!/bin/sh
'''exec' "$(dirname "$0")/python3" -B "$0" "$@"
' '''
import sys
from {m} import {f}
sys.exit({f}())
"""); b.chmod(0o755)


def linux(k, a):
    (k / "codium").rename(k / "nogai-studio"); (k / "bin/codium-tunnel").unlink(missing_ok=True)
    c = k / "bin/codium"; b = k / "bin/nogai"
    # Sıra önemli: önce dosya yolları, sonra görünen ad.
    b.write_text(c.read_text().replace("/usr/share/codium", "/opt/nogai-studio").replace("$VSCODE_PATH/codium", "$VSCODE_PATH/nogai-studio").replace("`codium\\`", "`nogai\\`").replace("'codium'", "'nogai'").replace("VSCodium", AD))
    b.chmod(0o755); c.unlink()
    shutil.rmtree(k / "resources/completions", ignore_errors=True)
    for f in (k / "locales").glob("*.pak"):
        if f.stem not in ("tr", "en-US"): f.unlink()
    tasinabilir_python(k, a)


def mac(k, a, gecici):
    """VSCodium.app'i NogAi Studio.app yapar. İmza bozulur; mac_yap.py yeniden imzalar."""
    c = k / f"{AD}.app/Contents"
    shutil.rmtree(c / "_CodeSignature", ignore_errors=True); (c / "CodeResources").unlink(missing_ok=True)
    (c / "MacOS/VSCodium").rename(c / f"MacOS/{AD}")
    # Electron yardımcı uygulamaları ana uygulamanın adıyla (CFBundleName) arar; hepsi birlikte değişmeli.
    for h in list((c / "Frameworks").glob("VSCodium Helper*.app")):
        y = h.with_name(h.name.replace("VSCodium", AD)); h.rename(y)
        for e in list((y / "Contents/MacOS").iterdir()): e.rename(e.with_name(e.name.replace("VSCodium", AD)))
        shutil.rmtree(y / "Contents/_CodeSignature", ignore_errors=True)
        f = y / "Contents/Info.plist"; d = plistlib.loads(f.read_bytes())
        d.update({x: d[x].replace("VSCodium", AD) for x in ("CFBundleName", "CFBundleDisplayName", "CFBundleExecutable") if x in d}, CFBundleExecutable=y.stem, CFBundleIdentifier="tr.nogai.studio.helper", CFBundleShortVersionString=SURUM, CFBundleVersion=SURUM)
        f.write_bytes(plistlib.dumps(d))
    r = c / "Resources"
    for x in r.glob("*.icns"): x.unlink()
    shutil.copy(gecici / "evren.icns", r / "evren.icns")
    f = c / "Info.plist"; d = plistlib.loads(f.read_bytes())
    d.update(CFBundleName=AD, CFBundleDisplayName=AD, CFBundleExecutable=AD, CFBundleIdentifier="tr.nogai.studio", CFBundleIconFile="evren.icns", CFBundleShortVersionString=SURUM, CFBundleVersion=SURUM,
             CFBundleGetInfoString=f"{AD} {SURUM}", LSMinimumSystemVersion="14.0", CFBundleURLTypes=[{"CFBundleTypeRole": "Viewer", "CFBundleURLName": AD, "CFBundleURLSchemes": ["nogai-studio"]}],
             CFBundleDocumentTypes=[{"CFBundleTypeName": "NogAi skill paketi", "CFBundleTypeExtensions": ["evrenskill"], "CFBundleTypeRole": "Editor", "LSHandlerRank": "Owner", "CFBundleTypeIconFile": "evren.icns"},
                                    {"CFBundleTypeName": "Klasör", "CFBundleTypeRole": "Editor", "LSItemContentTypes": ["public.folder"], "LSHandlerRank": "Alternate"}])
    for x in ("CFBundleIconName", "CFBundleHelpBookFolder", "CFBundleHelpBookName"): d.pop(x, None)
    metin = lambda v: marka(v) if isinstance(v, str) else v
    f.write_bytes(plistlib.dumps({x: metin(v) for x, v in d.items()}))
    b = r / "app/bin"; (b / "codium-tunnel").unlink(missing_ok=True)
    (b / "nogai").write_text((b / "codium").read_text().replace("MacOS/VSCodium", f"MacOS/{AD}").replace("'codium'", "'nogai'")); (b / "nogai").chmod(0o755); (b / "codium").unlink()
    tasinabilir_python(r, a)


def rag(k, a):
    """RAG-Anything: kendi Python kopyasında durur, çünkü kütüphane sürümleri skill'lerinkinden farklıdır."""
    h = k / "rag"; shutil.copytree(a.python, h, ignore=shutil.ignore_patterns("__pycache__", "include", "libs", "test", "idlelib", "turtledemo", "tkinter", "ensurepip"))
    komutlar = tekerleri_ac(a.rag, h / "Lib/site-packages")
    # RAG-Anything "mineru" programını PATH'te arar. Başlatıcı, yanındaki python.exe'yi kullanır.
    bas = (h / "Lib/site-packages/pip/_vendor/distlib/t64.exe").read_bytes()
    assert komutlar
    for ad, hedef in komutlar.items():
        m, f = hedef.split(":"); y = io.BytesIO()
        with zipfile.ZipFile(y, "w") as z: z.writestr(zipfile.ZipInfo("__main__.py"), f"import sys\nfrom {m} import {f}\nif __name__ == '__main__':\n    sys.exit({f}())\n")
        (h / f"{ad}.exe").write_bytes(bas + b"#!<launcher_dir>\\python.exe\r\n" + y.getvalue())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for x in ("taban", "dil", "cikti"): p.add_argument("--" + x, required=True)
    for x in ("python", "tekerler", "resedit", "rag"): p.add_argument("--" + x)
    a = p.parse_args(); k = Path(a.cikti)
    if k.exists(): sys.exit(f"{k} zaten var; boş bir yer verin.")
    macos = (Path(a.taban) / "VSCodium.app").exists()
    shutil.copytree(a.taban, k, symlinks=True, ignore=lambda d, l: {"evren-ajan"} & set(l))
    if macos: (k / "VSCodium.app").rename(k / f"{AD}.app")
    app, gecici = k / (f"{AD}.app/Contents/Resources/app" if macos else "resources/app"), k.with_name(k.name + "-simge")
    subprocess.run([sys.executable, str(KOK / "paket/paket_yaz.py"), str(KOK / "extension")], check=True)
    shutil.copytree(KOK / "extension", app / "extensions/evren-ajan", ignore=shutil.ignore_patterns("__pycache__"))
    turkce(app, Path(a.dil)); urun(app); varsayilanlar(app); simgeler(app, gecici)
    if macos: mac(k, a, gecici)
    elif (k / "codium").exists() and a.python: linux(k, a)
    elif a.python:
        windows(k, a, gecici)
        if a.rag: rag(k, a)
    (app / "LICENSE-dil-paketi.txt").write_text((Path(a.dil).parent.parent / "LICENSE.md").read_text(encoding="utf8"), encoding="utf8")
    print("Hazır:", k)
