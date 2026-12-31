"""Blender'ın içinde çalışır: `-- is.json` ile verilen işi yapar, sonucu sonuc.json dosyasına yazar."""
import json
import os
import sys
import traceback
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import motor as mt  # noqa: E402


def goruntu(is_, s, kare=None):
    """Önizleme resmi ve istenirse video. Süre bütçesini aşacaksa küçültür, kısaltır."""
    k, ad = is_["klasor"], is_["ad"]
    b, e = bpy.context.scene.frame_start, bpy.context.scene.frame_end
    genis = bool(is_.get("genis"))
    mt.cizim_ayari(*((1280, 720, 32) if genis else (960, 1200, 40)), is_["motor"])
    mt.resim(mt.klasor_yolu(k, ad, ".png"), kare)
    s["dosyalar"].append(ad + ".png")
    if not is_.get("video"):
        return
    n = e - b + 1
    boylar = ((1280, 720, 12), (960, 540, 8), (848, 480, 6), (640, 360, 6), (480, 270, 5)) if genis else ((720, 900, 16), (576, 720, 12), (480, 600, 10), (320, 400, 6))
    for en, boy, orn in boylar:
        mt.cizim_ayari(en, boy, orn, is_["motor"])
        gecici = mt.klasor_yolu(k, "_olcum", ".png")
        mt.resim(gecici, b)                              # ilk kare hazırlık süresini de içerir
        t = mt.resim(gecici, min(e, b + 1))
        os.remove(gecici)
        if t * n <= is_["butce"]:
            break
    else:
        n = max(is_.get("dongu", 24), int(is_["butce"] / t))
        n = min(n, e - b + 1)
        s["uyari"].append(f"Bilgisayar yavaş çizdiği için video {n / bpy.context.scene.render.fps:.1f} saniyeye kısaltıldı.")
    if (en, boy) != boylar[0][:2]:
        s["uyari"].append(f"Süre sınırına sığması için video {en}x{boy} çizildi.")
    print(f"Video çiziliyor: {n} kare, yaklaşık {t * n / 60:.1f} dakika", flush=True)
    mt.video(mt.klasor_yolu(k, ad, ".mp4"), b, b + n - 1)
    s["dosyalar"].append(ad + ".mp4")


def insan(is_, s):
    import insan as ins
    k = ins.kur(is_["insan"])
    s["bilgi"] = {**k.bilgi, "boy_cm": round(k.boy * 100, 1), "kalca_inisi_cm": float(k.bilgi.get("kalca_inisi_cm", 0))}
    is_["dongu"] = k.N
    mt.cizim_ayari(720, 900, 24, is_["motor"])
    bpy.context.scene.frame_set(1)
    yol = mt.klasor_yolu(is_["klasor"], is_["ad"], ".blend")
    mt.kaydet(yol)
    s["dosyalar"].append(is_["ad"] + ".blend")
    s["nesneler"] = mt.ozet()
    glb(is_, s, [k.isk, *k.nesneler], 1 + k.N)
    goruntu(is_, s, 1 + k.N // 2)


def sahne(is_, s):
    import sahne as sh
    kisiler, s["bilgi"] = sh.kur(is_["sahne"])
    sc = bpy.context.scene
    is_["genis"] = True
    mt.cizim_ayari(1280, 720, 24, is_["motor"])
    sc.frame_set(1)
    mt.kaydet(mt.klasor_yolu(is_["klasor"], is_["ad"], ".blend"))
    s["dosyalar"].append(is_["ad"] + ".blend")
    s["nesneler"] = [o for o in mt.ozet() if o["tur"] == "ARMATURE" or "(" not in o["ad"]]
    glb(is_, s, [o for o in sc.objects if o.type in {"MESH", "ARMATURE"} and o.name != "Zemin"])
    t = min((a for p in is_["sahne"]["kisiler"] for a, h in p["akis"] if h == "zipla"), default=None)
    goruntu(is_, s, min(sc.frame_end, round((t + 0.74) * sc.render.fps) + 1) if t is not None else sc.frame_end // 2)


def glb(is_, s, nesneler, son=None):
    """Oyun motoru ve web için GLB. Yürüyüş tek döngü olarak yazılır."""
    if not nesneler:
        return
    sc, eski = bpy.context.scene, bpy.context.scene.frame_end
    try:
        if son:
            sc.frame_end = son
        mt.glb(mt.klasor_yolu(is_["klasor"], is_["ad"], ".glb"), nesneler)
        s["dosyalar"].append(is_["ad"] + ".glb")
    except Exception as e:                               # GLB ek çıktıdır, model yine teslim edilir
        s["uyari"].append(f"GLB yazılamadı: {str(e).strip().splitlines()[-1][:200]}")
    finally:
        sc.frame_end = eski


def kod(is_, s):
    import bmesh
    import mathutils
    import math
    import random
    if is_.get("kaynak"):
        bpy.ops.wm.open_mainfile(filepath=is_["kaynak"], use_scripts=False)
    else:
        mt.temiz_sahne()
    random.seed(1)
    arac = SimpleNamespace(malzeme=mt.malzeme, renk=mt.renk, egriler=mt.egriler)
    g = {"__name__": "model", "bpy": bpy, "bmesh": bmesh, "mathutils": mathutils, "math": math, "random": random, "arac": arac}
    exec(compile(Path(is_["kod"]).read_text(encoding="utf-8"), "model.py", "exec"), g)
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    model = [o for o in sc.objects if o.type in {"MESH", "CURVE", "SURFACE", "META", "FONT", "ARMATURE"} and not any(k.name == "Sahne" for k in o.users_collection)]
    gorunen = [o for o in model if o.type != "ARMATURE" and not o.hide_render]
    if not gorunen:
        raise RuntimeError("Kod çalıştı ama sahnede görünür nesne yok.")
    if not sc.camera:
        a, b = mt.kutu(gorunen)
        mt.studyo(a, b, yon=(-0.75, -1.0, 0.55))
        mt.cizim_ayari(720, 900, 24, is_["motor"])
    hareketli = any(mt.egriler(o) for o in sc.objects)
    if not hareketli and not is_.get("kaynak"):
        sc.frame_start = sc.frame_end = 1
    mt.kaydet(mt.klasor_yolu(is_["klasor"], is_["ad"], ".blend"))
    s["dosyalar"].append(is_["ad"] + ".blend")
    s["nesneler"] = mt.ozet()
    glb(is_, s, model)
    is_["video"] = is_.get("video") and hareketli and sc.frame_end > sc.frame_start
    goruntu(is_, s, (sc.frame_start + min(sc.frame_end, sc.frame_start + 24)) // 2 if hareketli else sc.frame_current)


def film(is_, s):
    import film as fl
    fl.film(is_, s)
    s["nesneler"] = []


def bilgi(is_, s):
    bpy.ops.wm.open_mainfile(filepath=is_["kaynak"], use_scripts=False)
    sc = bpy.context.scene
    s["bilgi"] = {"kare": [sc.frame_start, sc.frame_end], "fps": sc.render.fps}
    s["nesneler"] = mt.ozet()


def main():
    is_ = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
    s = {"ok": False, "surum": bpy.app.version_string, "dosyalar": [], "uyari": []}
    try:
        {"insan": insan, "sahne": sahne, "kod": kod, "bilgi": bilgi, "film": film}[is_["is"]](is_, s)
        s["ok"] = True
    except BaseException as e:  # noqa: BLE001 - her hata modele düzeltmesi için aktarılır
        iz = [f for f in traceback.extract_tb(e.__traceback__) if f.filename in ("model.py",)]
        yer = f" (model.py, {iz[-1].lineno}. satır)" if iz else ""
        s["hata"] = f"{type(e).__name__}: {str(e).strip()}{yer}"
        traceback.print_exc()
    Path(is_["sonuc"]).write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")


main()
