"""NogAi Studio yerel görsel motoru teşhisi.

Motoru uygulamadan bağımsız açar, bir deneme görseli üretir ve nerede takıldığını Türkçe raporlar.
Yalnızca okur ve dener: NogAi'nin dosyalarını değiştirmez, internete bir şey göndermez.
"""
import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

WIN = sys.platform == "win32"
YEREL = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share")
_AYAR = Path.home() / ("Library/Application Support" if sys.platform == "darwin" else ".config")
GORSEL = YEREL / "EvrenStudio/gorsel" if WIN else _AYAR / "Evren Studio/User/globalStorage/evren.evren-ajan/gorsel"
GIZLI = subprocess.CREATE_NO_WINDOW if WIN else 0
AKISLAR = json.loads(r'''{"flux":{"ad":"FLUX.2 klein 4B","dosyalar":[["diffusion_models","flux-2-klein-4b-fp8.safetensors",4070624520],["text_encoders","qwen_3_4b_fp4_flux2.safetensors",3848213998],["vae","flux2-vae.safetensors",336211292]],"akis":{"1":{"class_type":"UNETLoader","inputs":{"unet_name":"flux-2-klein-4b-fp8.safetensors","weight_dtype":"default"}},"2":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen_3_4b_fp4_flux2.safetensors","type":"flux2","device":"default"}},"3":{"class_type":"VAELoader","inputs":{"vae_name":"flux2-vae.safetensors"}},"arti":{"class_type":"CLIPTextEncode","inputs":{"clip":["2",0],"text":"a red fox sitting in a snowy forest, photo"}},"eksi":{"class_type":"ConditioningZeroOut","inputs":{"conditioning":["arti",0]}},"bos":{"class_type":"EmptyFlux2LatentImage","inputs":{"width":1024,"height":1024,"batch_size":1}},"zaman":{"class_type":"Flux2Scheduler","inputs":{"steps":4,"width":1024,"height":1024}},"yon":{"class_type":"CFGGuider","inputs":{"model":["1",0],"positive":["arti",0],"negative":["eksi",0],"cfg":1}},"sec":{"class_type":"KSamplerSelect","inputs":{"sampler_name":"euler"}},"gurultu":{"class_type":"RandomNoise","inputs":{"noise_seed":1}},"ornekle":{"class_type":"SamplerCustomAdvanced","inputs":{"noise":["gurultu",0],"guider":["yon",0],"sampler":["sec",0],"sigmas":["zaman",0],"latent_image":["bos",0]}},"ac":{"class_type":"VAEDecode","inputs":{"samples":["ornekle",0],"vae":["3",0]}},"kaydet":{"class_type":"SaveImage","inputs":{"images":["ac",0],"filename_prefix":"evren"}}}},"sdxl":{"ad":"SDXL 1.0","dosyalar":[["checkpoints","sd_xl_base_1.0_0.9vae.safetensors",6938078334]],"akis":{"1":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":"sd_xl_base_1.0_0.9vae.safetensors"}},"arti":{"class_type":"CLIPTextEncode","inputs":{"clip":["1",1],"text":"a red fox sitting in a snowy forest, photo"}},"eksi":{"class_type":"CLIPTextEncode","inputs":{"clip":["1",1],"text":"blurry, low quality, distorted, watermark, text"}},"bos":{"class_type":"EmptyLatentImage","inputs":{"width":1024,"height":1024,"batch_size":1}},"ornekle":{"class_type":"KSampler","inputs":{"model":["1",0],"positive":["arti",0],"negative":["eksi",0],"latent_image":["bos",0],"seed":1,"steps":28,"cfg":6,"sampler_name":"dpmpp_2m","scheduler":"karras","denoise":1}},"ac":{"class_type":"VAEDecode","inputs":{"samples":["ornekle",0],"vae":["1",2]}},"kaydet":{"class_type":"SaveImage","inputs":{"images":["ac",0],"filename_prefix":"evren"}}}}}''')
KILIT = """
import os, sys, threading, time
if sys.argv[1] == "eski":
    threading.Thread(target=lambda: os.read(0, 1), daemon=True).start()
    time.sleep(1)
import numpy, scipy.linalg, torch
print("TAMAM", flush=True)
os._exit(0)
"""
satirlar = []


def yaz(metin=""):
    metin = str(metin)
    for uzun, kisa in ((str(YEREL), "%LOCALAPPDATA%"), (str(Path.home()), "%USERPROFILE%")):
        metin = re.sub(re.escape(uzun), lambda _: kisa, metin, flags=re.I)
    satirlar.append(metin)
    print(metin, flush=True)


def baslik(metin):
    yaz(f"\n== {metin}")


def ortam():
    e = {k: v for k, v in os.environ.items() if k.upper() not in ("PYTHONPATH", "PYTHONHOME", "ELECTRON_RUN_AS_NODE")}
    return {**e, "PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1", "HF_HUB_OFFLINE": "1"}


def durdur(p):
    """Yalnızca bu betiğin başlattığı süreci, altındakilerle birlikte kapatır."""
    if p.poll() is None:
        if WIN:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=GIZLI)
        else:
            p.kill()
    try:
        p.wait(15)
    except subprocess.TimeoutExpired:
        yaz("Uyarı: deneme süreci kapanmadı. Bilgisayarı yeniden başlatın.")


def kos(komut, sure, girdi=subprocess.DEVNULL):
    """(kod, çıktı, süre) döndürür. Süre dolarsa kod None olur. Çıktı dosyaya gider; kapanmayan alt süreç bekletmez."""
    bas = time.time()
    with tempfile.TemporaryFile() as f:
        try:
            p = subprocess.Popen(komut, stdin=girdi, stdout=f, stderr=subprocess.STDOUT, env=ortam(), creationflags=GIZLI)
        except OSError as e:
            return -1, str(e), 0
        try:
            kod = p.wait(sure)
        except subprocess.TimeoutExpired:
            kod = None
            durdur(p)
        gecen = time.time() - bas
        if p.stdin:
            try:
                p.stdin.close()
            except OSError:
                pass
        f.seek(0)
        return kod, f.read().decode("utf-8", "replace").strip(), gecen


def surecler():
    """Açık kalmış NogAi görsel motorları."""
    if not WIN:
        return []
    k = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
         "@(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object {$_.CommandLine -like '*evren_gorsel.py*sunucu*'} | "
         "ForEach-Object {[pscustomobject]@{pid=$_.ProcessId;dk=[int]((Get-Date)-$_.CreationDate).TotalMinutes;mb=[int]($_.WorkingSetSize/1MB);"
         "cpu=[int](($_.KernelModeTime+$_.UserModeTime)/1e7);komut=$_.CommandLine}}) | ConvertTo-Json -Compress")
    kod, cikti, _ = kos(["powershell", "-NoProfile", "-Command", k], 60)
    try:
        v = json.loads(cikti) if kod == 0 and cikti else []
        return v if isinstance(v, list) else [v]
    except ValueError:
        return []


def sistem(gorsel):
    baslik("Bilgisayar")
    if WIN:
        import ctypes

        class Bellek(ctypes.Structure):
            _fields_ = [("n", ctypes.c_ulong), ("yuzde", ctypes.c_ulong)] + [(a, ctypes.c_ulonglong) for a in ("top", "bos", "stop", "sbos", "vt", "vb", "x")]
        b = Bellek()
        b.n = ctypes.sizeof(b)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(b))
        v = sys.getwindowsversion()
        yaz(f"Windows {v.major}.{v.minor}.{v.build}")
        yaz(f"Bellek: {b.top / 2**30:.1f} GB, boş {b.bos / 2**30:.1f} GB; disk belleğiyle birlikte boş {b.sbos / 2**30:.1f} GB")
    yaz(f"Diskte boş yer: {shutil.disk_usage(gorsel if gorsel.exists() else Path.home()).free / 1e9:.0f} GB")
    kod, cikti, _ = kos(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.used", "--format=csv,noheader"], 30)
    yaz(f"Ekran kartı: {cikti}" if kod == 0 else "Ekran kartı: nvidia-smi çalışmadı")


def surum():
    for k in (YEREL / "Programs/NogAi Studio/resources/app/extensions/evren-ajan", YEREL / "Programs/Evren Studio/resources/app/extensions/evren-ajan", Path(__file__).resolve().parents[min(3, len(Path(__file__).resolve().parents) - 1)]):
        f = k / "python/evren_gorsel.py"
        if f.is_file():
            try:
                s = json.loads((k / "package.json").read_text("utf-8")).get("version", "?")
            except (OSError, ValueError):
                s = "?"
            return s, "os.read(0" in f.read_text("utf-8")
    return None, None


def motor(python, comfy, modeller, akis, kur, sure_ac, sure_uret):
    """ComfyUI'yi geçici klasörlerle açar, istenirse bir görsel üretir."""
    gecici = Path(tempfile.mkdtemp(prefix="evren-teshis-"))
    sonuc = {"acildi": False, "uretildi": None, "neden": ""}
    for a in ("input", "output", "temp", "user"):
        (gecici / a).mkdir()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    komut = [str(python), "-s", str(comfy / "main.py"), "--listen", "127.0.0.1", "--port", str(port), "--disable-auto-launch", "--disable-all-custom-nodes",
             "--disable-partner-nodes", "--disable-metadata", "--offline", "--models-directory", str(modeller)]
    for a in ("input", "output", "temp", "user"):
        komut += [f"--{a}-directory", str(gecici / a)]
    if kur == "cpu":
        komut.append("--cpu")
    acici = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def iste(yol, govde=None):
        r = urllib.request.Request(f"http://127.0.0.1:{port}{yol}", None if govde is None else json.dumps(govde).encode(), {"Content-Type": "application/json"})
        with acici.open(r, timeout=20) as y:
            return json.load(y)

    gunluk = []
    p = subprocess.Popen(komut, cwd=comfy, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=ortam(), creationflags=GIZLI)

    def oku():
        for ham in p.stdout:
            gunluk.append(re.sub(r"\x1b\[[0-9;]*m", "", ham.decode("utf-8", "replace")).rstrip())
    okuyan = threading.Thread(target=oku, daemon=True)
    okuyan.start()

    def bekle(sure, hazir, ad):
        bas = bildir = time.time()
        while time.time() - bas < sure:
            if p.poll() is not None:
                sonuc["neden"] = f"motor kendiliğinden kapandı (kod {p.returncode})"
                return None
            try:
                v = hazir()
                if v:
                    return v, time.time() - bas
            except (OSError, ValueError):
                pass
            if time.time() - bildir > 15:
                bildir = time.time()
                print(f"   {ad}: {bildir - bas:.0f} sn. Son satır: {(gunluk or ['henüz çıktı yok'])[-1][:110]}", flush=True)
            time.sleep(1)
        sonuc["neden"] = f"{sure // 60} dakikada bitmedi"
        return None

    try:
        r = bekle(sure_ac, lambda: iste("/system_stats"), "Motor açılıyor")
        if r:
            sonuc["acildi"] = True
            yaz(f"Motor {r[1]:.0f} saniyede açıldı.")
            for a in r[0].get("devices", []):
                yaz(f"Motorun gördüğü aygıt: {a.get('name')}, {a.get('vram_total', 0) / 2**30:.1f} GB, boş {a.get('vram_free', 0) / 2**30:.1f} GB")
            if akis:
                sonuc["uretildi"] = False
                yaz("Deneme görseli üretiliyor (1024x1024). İlk seferde model yüklendiği için birkaç dakika sürebilir.")
                kimlik = iste("/prompt", {"prompt": akis})["prompt_id"]
                r = bekle(sure_uret, lambda: iste(f"/history/{kimlik}").get(kimlik), "Üretiliyor")
                if r:
                    durum = r[0].get("status", {})
                    dosyalar = list((gecici / "output").rglob("*.png"))
                    if durum.get("status_str") == "success" and dosyalar:
                        sonuc["uretildi"] = True
                        sonuc["dosya"] = dosyalar[0].read_bytes()
                        yaz(f"Görsel {r[1]:.0f} saniyede üretildi.")
                    else:
                        h = next((m[1] for m in durum.get("messages", []) if m[0] == "execution_error"), {})
                        sonuc["neden"] = f"{h.get('exception_type', 'hata')}: {str(h.get('exception_message', '')).strip()[:400]}"
    except urllib.error.HTTPError as e:
        sonuc["neden"] = f"iş kabul edilmedi: {e.read().decode('utf-8', 'replace')[:400]}"
    except OSError as e:
        sonuc["neden"] = str(e)
    finally:
        durdur(p)
        okuyan.join(5)
        shutil.rmtree(gecici, ignore_errors=True)
    if sonuc["neden"]:
        yaz(f"Sorun: {sonuc['neden']}")
    baslik("Motor günlüğünün sonu")
    for s in [s for s in gunluk if s.strip()][-40:] or ["(motor hiç çıktı vermedi)"]:
        yaz("  " + s[:300])
    return sonuc


def main(argv=None):
    a = argparse.ArgumentParser(description="NogAi Studio yerel görsel motoru teşhisi")
    a.add_argument("--klasor", type=Path, default=GORSEL, help="görsel motorunun klasörü")
    a.add_argument("--modeller", type=Path, help="modeller başka klasördeyse o klasör")
    a.add_argument("--uretme", action="store_true", help="yalnızca motorun açılmasını dene, görsel üretme")
    a.add_argument("--rapor", type=Path, help="raporun yazılacağı klasör (varsayılan: Masaüstü)")
    a = a.parse_args(argv)
    g = a.klasor.absolute()
    sonuc = []
    yaz("NogAi Studio yerel görsel motoru teşhisi, " + time.strftime("%d.%m.%Y %H:%M"))
    sistem(g)

    baslik("Kurulum")
    s, hatali = surum()
    yaz(f"NogAi Studio sürümü: {s or 'bulunamadı'}")
    if hatali:
        yaz("Bu sürümde, motorun açılışını kilitleyebilen eski kapanma bekçisi var.")
    try:
        isaret = json.loads((g / "kurulum.json").read_text("utf-8"))
    except (OSError, ValueError):
        isaret = None
    python, comfy = g / ("ortam/Scripts/python.exe" if WIN else "ortam/bin/python"), g / "comfy"
    eksik = [ad for ad, var in (("kurulum.json", isaret), ("Python ortamı", python.is_file()), ("ComfyUI", (comfy / "main.py").is_file())) if not var]
    yaz(f"Klasör: {g}")
    yaz("Eksik: " + ", ".join(eksik) if eksik else f"Motor dosyaları yerinde (kurulum türü: {isaret.get('kur', '?')}).")

    acik = surecler()
    for x in acik:
        yaz(f"Açık motor süreci: {x['pid']}, {x['dk']} dakikadır açık, {x['mb']} MB bellek, {x['cpu']} saniye işlemci kullanmış")
    modeller = a.modeller
    if not modeller and (m := re.search(r'--models-directory\s+(?:"([^"]+)"|(\S+))', " ".join(x["komut"] or "" for x in acik))):
        modeller = Path(m[1] or m[2])
    modeller = (modeller or g / "models").absolute()
    model = None
    yaz(f"Model klasörü: {modeller}")
    for ad, v in AKISLAR.items():
        durum = [(d, (modeller / tur / d).stat().st_size if (modeller / tur / d).is_file() else 0, boy) for tur, d, boy in v["dosyalar"]]
        if any(b for _, b, _ in durum):
            for d, b, boy in durum:
                yaz(f"  {d}: " + ("tam" if b == boy else "yok" if not b else f"eksik indirilmiş ({b / 1e9:.2f} / {boy / 1e9:.2f} GB)"))
            if all(b == boy for _, b, boy in durum):
                model = model or ad
    if not model:
        yaz("  Tam inmiş model bulunamadı. Modeller başka klasördeyse betiği --modeller KLASÖR ile çalıştırın.")

    if eksik:
        sonuc.append("Motorun kurulumu eksik: " + ", ".join(eksik) + ". Görsel modeli sayfasından Kur düğmesine basın.")
    else:
        baslik("PyTorch ve ekran kartı")
        kod, cikti, sn = kos([str(python), "-I", "-c", "import torch;print(torch.__version__, 'CUDA', torch.version.cuda);c=torch.cuda.is_available();print(c and torch.cuda.get_device_name(0));c and print('hesap', float((torch.ones(512,512,device='cuda')@torch.ones(512,512,device='cuda')).sum()))"], 240)
        yaz(cikti[-1500:] or "(çıktı yok)")
        yaz(f"Süre: {sn:.0f} sn, " + ("tamam" if kod == 0 else "süre doldu" if kod is None else f"hata kodu {kod}"))
        if kod != 0:
            sonuc.append("Motorun Python ortamı, artık olmayan bir program klasörünü arıyor. NogAi Studio 1.19.1 veya sonrasını kurup Ayarlar > Görsel modeli sayfasını açın; ortam kendiliğinden onarılır, modeller yeniden inmez."
                         if "did not find executable" in cikti else "PyTorch açılmıyor. Neden, yukarıdaki PyTorch bölümünde yazıyor.")
        else:
            if isaret.get("kur", "").startswith("cu") and "hesap" not in cikti:
                sonuc.append("PyTorch ekran kartını kullanamıyor. NVIDIA sürücüsünü güncelleyin.")
            baslik("Kilitlenme denemesi")
            _, c1, s1 = kos([str(python), "-I", "-c", KILIT, "yeni"], 120)
            _, c2, s2 = kos([str(python), "-I", "-c", KILIT, "eski"], 90, subprocess.PIPE)
            yeni, eski = "TAMAM" in c1, "TAMAM" in c2
            yaz(f"Bekçisiz açılış: {'tamam' if yeni else 'olmadı'} ({s1:.0f} sn)")
            yaz(f"1.7.1'deki bekçiyle açılış: {'tamam' if eski else 'kilitlendi'} ({s2:.0f} sn)")
            for c, iyi in ((c1, yeni), (c2, eski)):
                if not iyi and c:
                    yaz("  " + c[-600:])
            if yeni and not eski:
                sonuc.append("Takılmanın nedeni kesinleşti: 1.7.1'in kapanma bekçisi motoru açılışta kilitliyor. " + ("1.7.2 sürümünü kurun; modelleri yeniden indirmeniz gerekmez." if hatali or not s else "Kurulu sürümde bu düzeltilmiş."))
            elif yeni:
                sonuc.append("Kapanma bekçisi bu bilgisayarda kilitlenmeye yol açmadı; neden başka bir yerde.")
            baslik("Motorun gerçek açılışı")
            r = motor(python, comfy, modeller, AKISLAR[model]["akis"] if model and not a.uretme else None, isaret.get("kur"), 480, 1200)
            if not r["acildi"]:
                sonuc.append(f"Motor uygulama dışında da açılmadı: {r['neden']}.")
            elif r["uretildi"]:
                sonuc.append(f"{AKISLAR[model]['ad']} bu bilgisayarda çalışıyor; deneme görseli kaydedildi.")
            elif r["uretildi"] is False:
                sonuc.append(f"Motor açılıyor ama görsel üretilemedi: {r['neden']}")
            else:
                sonuc.append("Motor sorunsuz açılıyor. Görsel üretimi denenmedi.")
    if acik:
        sonuc.append("Arka planda bir motor süreci açık. Şu anda görsel üretmiyorsanız NogAi Studio'yu kapatıp bilgisayarı bir kez yeniden başlatın.")

    baslik("SONUÇ")
    for x in sonuc:
        yaz("- " + x)
    hedef = a.rapor
    if not hedef:
        adaylar = [Path(os.environ[k]) / "Desktop" for k in ("OneDrive", "USERPROFILE") if os.environ.get(k)]
        adaylar += [Path(os.environ["OneDrive"]) / "Masaüstü"] if os.environ.get("OneDrive") else []
        hedef = next((k for k in adaylar if k.is_dir()), Path.home())
    hedef.mkdir(parents=True, exist_ok=True)
    if not eksik and "r" in locals() and r.get("dosya"):
        (hedef / "evren-deneme.png").write_bytes(r["dosya"])
        print(f"\nDeneme görseli: {hedef / 'evren-deneme.png'}")
    (hedef / "evren-teshis.txt").write_text("\n".join(satirlar) + "\n", "utf-8")
    print(f"Rapor: {hedef / 'evren-teshis.txt'}")


def motor_teshis(uret: bool = True) -> str:
    """Yerel görsel motorunu dener ve raporu döndürür."""
    from evren_sdk import cikti_yolu
    satirlar.clear()
    rapor = Path(cikti_yolu("evren-teshis.txt"))
    main(["--rapor", str(rapor.parent)] + ([] if uret else ["--uretme"]))
    return "\n".join(satirlar)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
