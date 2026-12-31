"""Hikâye filmi: tariften sahneleri kurar, altyazıyı ve sesi zamanlar, kareleri çizer, tek videoda birleştirir."""
import math
import os
import re
import tempfile
import time
import wave

import bpy

import motor as mt
from cizgi import KAT, TARZ, Cizer, Kayit
from oyun import yum

FPS = 24
BICIM = {"dikey": (9, 16), "kare": (16, 16), "yatay": (16 * 16 / 9, 16)}          # görünen alan, birim
BOY = {"dikey": (1080, 1920), "kare": (1080, 1080), "yatay": (1920, 1080)}
ALTYAZI = {  # en çok kelime, en çok harf, satır, boy, renk, vurgu, kontur, yer
    "cizgi": (2, 13, 1, 1.35, "#ffffff", "#ffd93b", "#120c0a", 4.7), "koyu": (5, 30, 1, 0.62, "#eef2ff", "#ffd98a", "#070b1c", 6.2),
    "parsomen": (3, 18, 1, 1.0, "#ffd21f", "#ffd21f", "#17110a", 6.1), "masal": (6, 32, 2, 0.98, "#ffffff", "#ff9a2e", "#1a120c", -4.6)}


# ------------------------------------------------------------------ zaman
def okuma_suresi(m):
    return max(0.9, len(m) / 14.5 + 0.18 * len(re.findall(r"[,.;:!?…]", m)))


def kelime_zamani(metin, sure):
    k = metin.split()
    a = [len(x) + 2 + (4 if x[-1] in ".!?…" else 2 if x[-1] in ",;:" else 0) for x in k]
    top, t, out = sum(a) or 1, 0.0, []
    for x, y in zip(k, a):
        out.append((x, t, t + sure * y / top))
        t += sure * y / top
    return out


def zarf(yol, fps=FPS):
    """Ses dosyasının kare kare yüksekliği (0-1): ağız buna göre açılır."""
    import numpy as np
    with wave.open(yol) as w:
        n, g, k, hz = w.getnframes(), w.getsampwidth(), w.getnchannels(), w.getframerate()
        d = np.frombuffer(w.readframes(n), {1: np.uint8, 2: np.int16, 4: np.int32}[g]).astype(float)
    if g == 1:
        d -= 128
    d = d[:len(d) // k * k].reshape(-1, k).mean(1)
    a = max(1, hz // fps)
    r = np.sqrt((d[:len(d) // a * a].reshape(-1, a) ** 2).mean(1)) if len(d) >= a else np.zeros(1)
    r = r / (np.percentile(r, 92) or 1)
    return [float(x) for x in np.clip(np.where(r < 0.12, 0, r), 0, 1)]


def zamanla(s):
    """Sahnenin sözlerini sıraya koyar, sahne süresini bulur."""
    t = float(s.get("bas_bosluk", 0.25))
    for m in s.get("metin") or []:
        t = max(t, float(m["saniye"])) if m.get("saniye") is not None else t
        m["a"] = t
        m["b"] = t = t + (m.get("ses_sure") or okuma_suresi(m["soz"]))
        t += 0.18
    son = max([t + 0.3 if s.get("metin") else 0] + [float(h.get("saniye") or 0) + float(h.get("sure") or 1) for k in s.get("karakterler") or [] for h in k.get("hareketler") or []])
    s["T"] = float(s.get("sure") or 0) or max(son, 2.0)
    if s.get("metin"):                                   # söz yarıda kesilmesin
        s["T"] = max(s["T"], t)
    s["kare"] = round(s["T"] * FPS)


def basla_konusma(s, oyunlar):
    """Konuşanın ağzını ve elini söze bağlar."""
    for m in s.get("metin") or []:
        o = oyunlar.get(m.get("kim"))
        if o:
            o.konusma.append((m["a"], m["b"], zarf(m["ses"]) if m.get("ses") else None))


# ------------------------------------------------------------------ altyazı
def altyazi(c, s, kayit, sinif, yer=None):
    """Kelime kelime altyazı. Dönen boş nesne kamera önünde durur."""
    kok = c.bos("Altyazı")
    kok.parent = None
    en_k, harf, satir, boy, renk, vurgu, kontur, y0 = ALTYAZI[sinif]
    y0 = {"ust": 5.2, "orta": 0.0, "alt": -5.2}.get(yer, y0)
    vurgu_renk = s.get("vurgu") or vurgu
    n, parca = s["kare"], []
    for m in s.get("metin") or []:
        g = []
        for x, a, b in kelime_zamani(m["soz"], m["b"] - m["a"]):
            if g and (len(g) >= en_k or sum(len(q[0]) + 1 for q in g) + len(x) > harf or g[-1][0][-1] in ".!?…"):
                parca.append(g)
                g = []
            g.append((x, a + m["a"], b + m["a"]))
        if g:
            parca.append(g)
    tip = "Baloo2.ttf" if sinif == "parsomen" else None        # kalın konturda el yazısı dikenlenir
    nesne, kz = [], 12 if sinif == "masal" else 1        # yakın kamerada katman aralığı açılır
    for g in parca:
        k = c.bos("Altyazı " + g[0][0], kok, 0, y0, 4000 if sinif != "masal" else 0)
        w = []
        for x, a, b in g:
            x = x.rstrip(".,;") if sinif == "cizgi" else x
            tek = len(g) == 1 or vurgu_renk == renk
            y = {"n": c.yazi(x, boy, vurgu_renk if tek and sinif == "cizgi" and len(g[0][0]) > 9 else renk, None, font=tip, ust=k, z=2 * kz)}
            if not tek:
                y["v"] = c.yazi(x, boy, vurgu_renk, None, font=tip, ust=k, z=3 * kz)
            if kontur:
                y["k"] = c.yazi(x, boy, kontur, None, font=tip, ust=k, z=0)
                y["k"].data.bevel_depth, y["k"].data.bevel_resolution = 0.13 * boy if sinif != "masal" else 0.09 * boy, 3
            w.append((y, a, b))
        nesne.append((k, w))
    bpy.context.view_layer.update()
    for i, (k, w) in enumerate(nesne):
        bos_ = 0.27 * boy
        gen = [y["n"].dimensions.x for y, _, _ in w]
        sat = [[]]
        for j, g in enumerate(gen):                      # sığmayan alt satıra geçer
            if sat[-1] and satir > 1 and sum(gen[q] + bos_ for q in sat[-1]) + g > c.en - 1.0:
                sat.append([])
            sat[-1].append(j)
        gor = max(sum(gen[q] for q in r) + bos_ * (len(r) - 1) for r in sat)
        o = min(1.0, (c.en - 0.7) / max(gor, 0.1))
        for r, q in enumerate(sat):
            uzak = 16 / (2 * 12 / 32)                    # masal kamerasında altyazının uzaklığı: öndeki katman büyük görünmesin
            x = -(sum(gen[j] for j in q) + bos_ * (len(q) - 1)) / 2
            for j in q:
                for v in w[j][0].values():
                    v.location.x, v.location.z = x + gen[j] / 2, -r * boy * 1.12
                    if sinif == "masal":
                        k_ = 1 + v.location.y / uzak
                        v.location.x *= k_
                        v.location.z = ((y0 + o * v.location.z) * k_ - y0) / o
                        v.scale.x, v.scale.y = k_, k_
                x += gen[j] + bos_
        a = w[0][1]
        b = nesne[i + 1][1][0][1] if i + 1 < len(nesne) and nesne[i + 1][1][0][1] - w[-1][2] < 0.4 else w[-1][2] + 0.1
        for f in range(n + 1):
            t = f / FPS
            acik = a <= t < b
            u = (t - a) / 0.13
            e = o * ((0.72 + 0.28 * yum(u) + 0.1 * math.sin(math.pi * min(1, max(0, u)))) if sinif in ("cizgi", "parsomen") else 1)
            for ek in (0, 2):
                kayit.yaz(k, "scale", ek, f + 1, e if acik else o)
            for y, wa, wb in w:
                simdi = wa <= t < wb
                for ad, q in y.items():
                    gizle = not acik or (ad == "v" and not simdi) or (ad == "n" and "v" in y and simdi)
                    for alan in ("hide_render", "hide_viewport"):
                        kayit.yaz(q, alan, -1, f + 1, gizle)
    return kok


# ------------------------------------------------------------------ düz çizim sahnesi
def _kamera_2b(sc, c):
    kd = bpy.data.cameras.new("Kamera")
    kd.type, kd.ortho_scale, kd.sensor_fit, kd.clip_end = "ORTHO", 16, "VERTICAL", 200
    k = bpy.data.objects.new("Kamera", kd)
    k.location, k.rotation_euler = (0, -60, 0), (math.pi / 2, 0, 0)
    c.kol.objects.link(k)
    sc.camera = k


def kamera_yolu(ad, t, T, sert=1.0):
    """Dönüş: (yakınlık, odağa kayma 0-1, yatay, düşey)."""
    u = yum(t / T)
    ad = ad or "yavas"
    r = {"sabit": (1, 0, 0, 0), "yavas": (1 + 0.05 * u, 0.3 * u, 0, 0), "yaklas": (1 + 0.45 * u, u, 0, 0), "uzaklas": (1.45 - 0.45 * u, 1 - u, 0, 0), "yakin": (1.6 + 0.06 * u, 1, 0, 0),
         "saga": (1.15, 0, 0.62 * (1 - 2 * u), 0), "sola": (1.15, 0, 0.62 * (2 * u - 1), 0), "yukari": (1.15, 0, 0, 1.1 * (1 - 2 * u)), "asagi": (1.15, 0, 0, 1.1 * (2 * u - 1)),
         "sarsinti": (1.06, 0, 0.1 * math.sin(t * 47) * sert, 0.1 * math.sin(t * 39 + 1) * sert)}
    return r.get(ad, r["yavas"])


def cizdir(kayit, ogeler, a, sure, f0=1):
    """Parşömende çizim: önce çizgiler sırayla, ardından boya."""
    top = sum(u for _, y, u in ogeler if y == "ciz") or 1
    t = 0.0
    for o, y, u in ogeler:
        if y == "ciz":
            b0, b1 = a + sure * 0.8 * t / top, a + sure * 0.8 * (t + u) / top
            t += u
            anlar = [(0, 0.0), (b0, 0.0), (max(b1, b0 + 1.01 / FPS), 1.1)]
        else:
            b0 = a + sure * 0.8 * t / top
            anlar = [(0, 0.0), (b0 + 0.05, 0.0), (b0 + 0.4, float(o[y]))]
        kare, son = {}, None
        for q, v in anlar:
            kare[f0 + round(q * FPS)] = v
        for f, v in sorted(kare.items()):
            kayit.yaz(o, f'["{y}"]', -1, f, v)


def nesne_oynat(c, kayit, dis, ic, p, T, n):
    """Nesnenin girişi, çıkışı, gitmesi ve sürekli hareketi."""
    a, b = float(p.get("saniye") or 0), float(p.get("bitis") or T + 9)
    gir = p.get("giris") or ("zipla" if a > 0 else "yok")
    x0, y0 = dis.location.x, dis.location.z
    bo, har, g = dis.scale.x, p.get("hareket"), p.get("git") or {}
    ix, iz, ib = ic.location.x, ic.location.z, ic.scale.x
    for f in range(n + 1):
        t = f / FPS
        u = (t - a) / 0.35
        e, dx, dy = 1.0, 0.0, 0.0
        if t < a and (a > 0):
            e = 0.0
        elif gir == "zipla" and a >= 0 and u < 1.6:
            u = max(0, u)
            e = 1 - math.exp(-5 * u) * math.cos(u * 7)
        elif gir in ("sol", "sag", "ust", "alt"):
            q = 1 - yum(u * 0.6)
            dx, dy = {"sol": -c.en, "sag": c.en}.get(gir, 0) * q, {"ust": 16, "alt": -16}.get(gir, 0) * q
        if t > b:
            e *= max(0.0, 1 - (t - b) / 0.2)
        if g:
            q = yum((t - float(g.get("saniye") or 0)) / float(g.get("sure") or 1))
            dx += (float(g.get("x", x0 / (c.en / 2))) * c.en / 2 - x0) * q
            dy += ((float(g["y"]) - y0) if g.get("y") is not None else 0) * q + float(g.get("yay") or 0) * math.sin(math.pi * q)
        for i, v in ((0, max(e, 1e-4) * bo), (2, max(e, 1e-4) * bo)):
            kayit.yaz(dis, "scale", i, f + 1, v)
        kayit.yaz(dis, "location", 0, f + 1, x0 + dx)
        kayit.yaz(dis, "location", 2, f + 1, y0 + dy)
        if har:
            s = math.sin(t * 2.4)
            if har == "sallan":
                kayit.yaz(ic, "rotation_euler", 1, f + 1, 0.12 * s)
            elif har == "suz":
                kayit.yaz(ic, "location", 2, f + 1, iz + 0.22 * s)
            elif har == "don":
                kayit.yaz(ic, "rotation_euler", 1, f + 1, t * 1.6)
            elif har == "nabiz":
                for i in (0, 2):
                    kayit.yaz(ic, "scale", i, f + 1, ib * (1 + 0.08 * math.sin(t * 6)))
            elif har == "titre":
                kayit.yaz(ic, "location", 0, f + 1, ix + 0.06 * math.sin(t * 55))


def salinimlar(c, kayit, n):
    for o, yol, i, gen, hiz, faz, orta in c.salinim:
        b = getattr(o, yol)[i] if yol == "location" or orta is None else orta
        for f in range(0, n + 1, 2):
            t = f / FPS
            v = gen * t if hiz == "don" else b + gen * math.sin(2 * math.pi * hiz * t + faz)
            kayit.yaz(o, yol, i, f + 1, v)


def kur_2b(sc, kol, f, s, sira):
    import esya
    from tip import Tip
    en = BICIM[f["bicim"]][0]
    tarz = s.get("tarz") or f["tarz"]
    c = Cizer(tarz, kol, s.get("zaman") or f.get("zaman") or "gunduz", en)
    c.rnd.seed(sira * 31 + 5)
    _kamera_2b(sc, c)
    mek = s.get("mekan") or {"koyu": "koyu", "parsomen": "parsomen"}.get(tarz, "koy")
    s["mekan"] = mek
    esya.MEKAN[mek](c, s)
    c.cizilen.clear()                                    # arka plan baştan hazır durur
    kayit, n, T, adimli = Kayit(), s["kare"], s["T"], set()
    varlik = [("k", k) for k in s.get("karakterler") or []] + [("n", o) for o in s.get("nesneler") or []]
    for t, v in varlik:
        v.setdefault("y", -5.8 if t == "k" else -5.4)
    varlik.sort(key=lambda q: (int(q[1].get("katman") or 0), -float(q[1]["y"])))
    oyunlar, tipler, odak = {}, [], None
    ks = [k for t, k in varlik if t == "k"]
    for i, (t, v) in enumerate(varlik):
        x, y, b = float(v.get("x") or 0) * en / 2, float(v["y"]), float(v.get("boyut") or 1)
        bas = len(c.cizilen)
        if t == "k":
            if not v.get("bakis"):
                ort = sum(float(k.get("x") or 0) for k in ks) / len(ks)
                v["bakis"] = "on" if len(ks) == 1 else "sag" if float(v.get("x") or 0) < ort else "sol"
            c.figur = True
            p = Tip(c, v, x, y, b, i, T, sira * 10 + i)
            c.figur = False
            tipler.append(p)
            oyunlar[v["ad"]] = p.oyun
            if e := v.get("elde"):
                e = {"tur": e} if isinstance(e, str) else dict(e)
                e.setdefault("ad", e["tur"])
                e["ayaksiz"] = True
                el = p.kol[v.get("el") or ("L" if v["bakis"] == "sol" else "R")][2]
                u = c.bos("Elde " + e["ad"], el, 0, -0.35, -1.8)
                q = 0.75 * float(e.get("boyut") or 1)
                u.scale = (q, 1, q)
                esya.ESYA[e["tur"]](c, u, e)
            a = 0.1
        else:
            dis = c.bos(v.get("ad") or v["tur"], None, x, y, i * 100)
            dis.scale = (b, 1, b)
            ic = c.bos("Hareket", dis)
            v.setdefault("ad", v["tur"])
            esya.ESYA[v["tur"]](c, ic, v)
            nesne_oynat(c, kayit, dis, ic, v, T, n)
            a = float(v.get("saniye") or 0)
        if tarz == "parsomen":
            og = c.cizilen[bas:]
            cizdir(kayit, og, a, min(2.2, T * 0.5) if t == "n" else 1.3)
    basla_konusma(s, oyunlar)
    for p in tipler:
        adimli |= p.oynat(kayit, 1, FPS, T)
    salinimlar(c, kayit, n)
    if s.get("hava"):
        esya.hava(c, s["hava"], T, kayit, 1, FPS)
    # kamera hareketi: bütün dünya ölçeklenir, altyazı yerinde kalır
    km = s.get("kamera") or {}
    km = {"hareket": km} if isinstance(km, str) else km
    od = next((p for p in tipler if p.p["ad"] == km.get("odak")), tipler[0] if tipler else None)
    fx, fy = (od.yer[0], od.yer[1] + 5.6 * od.olcek) if od else (0.0, -1.0)
    if od and km.get("hareket") not in ("yakin",):
        fy -= 1.0
    for k in range(n + 1):
        z, o, dx, dy = kamera_yolu(km.get("hareket"), k / FPS, T)
        px = max(-1, min(1, fx * o * (z - 1) / z / (en / 2 * (1 - 1 / z) + 1e-6))) * en / 2 * (1 - 1 / z) if z > 1 else 0
        hx = fx * o
        hx = max(-en / 2 * 1.15 * (1 - 1 / z), min(en / 2 * 1.15 * (1 - 1 / z), hx)) if z > 1 else 0
        hy = max(-8 * (1 - 1 / z), min(8 * (1 - 1 / z), fy * o)) if z > 1 else 0
        for i, v in ((0, z), (2, z)):
            kayit.yaz(c.kok, "scale", i, k + 1, v)
        kayit.yaz(c.kok, "location", 0, k + 1, -hx * z + dx)
        kayit.yaz(c.kok, "location", 2, k + 1, -hy * z + dy)
    if f.get("altyazi", True):
        altyazi(c, s, kayit, tarz, s.get("altyazi_yeri") or f.get("altyazi_yeri"))
    kayit.bitir(adimli)


# ------------------------------------------------------------------ film
def kur(f):
    """Her hikâye sahnesi ayrı bir Blender sahnesi olur."""
    mt.temiz_sahne()
    ilk, out = bpy.context.scene, []
    for i, s in enumerate(f["sahneler"]):
        zamanla(s)
        sc = bpy.data.scenes.new(f"Sahne {i + 1}")
        bpy.context.window.scene = sc
        sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, s["kare"]
        kol = bpy.data.collections.new(f"Sahne {i + 1}")
        sc.collection.children.link(kol)
        if (s.get("tarz") or f["tarz"]) == "masal":
            import masal
            masal.kur(sc, kol, f, s, i)
        else:
            kur_2b(sc, kol, f, s, i)
        out.append(sc)
        print(f"Sahne {i + 1} kuruldu: {s['T']:.1f} sn, {len(kol.objects)} nesne", flush=True)
    bpy.data.scenes.remove(ilk)
    return out


def ayar(sc, duz, en, boy, ornek, motor):
    bpy.context.window.scene = sc
    # tüylü sahneler ağırdır: uygun ekran kartı varsa kendiliğinden kullanılır
    mt.cizim_ayari(en, boy, ornek, "GPU" if motor == "CYCLES" and not duz else "CYCLES" if duz and motor == "EEVEE" else motor)
    if duz:
        cy = sc.cycles
        cy.use_denoising, cy.use_adaptive_sampling, cy.samples = False, True, ornek
        cy.adaptive_threshold, cy.adaptive_min_samples = 0.02, 3
        cy.max_bounces = cy.diffuse_bounces = cy.glossy_bounces = 0
        cy.transparent_max_bounces, cy.filter_width = 24, 1.2
    elif motor != "EEVEE":                               # tüyde ışık sekmesi pahalı, yerini gök ışığı tutar
        cy = sc.cycles
        cy.max_bounces = cy.diffuse_bounces = cy.glossy_bounces = 1
        cy.use_fast_gi, cy.ao_bounces, cy.ao_bounces_render = True, 1, 1
        sc.world.light_settings.distance = 0.6
        cy.caustics_reflective = cy.caustics_refractive = False
        cy.adaptive_threshold = 0.05
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    sc.render.film_transparent = False


def filmi_ciz(is_, s, f, sahneler):
    k, ad = is_["klasor"], is_["ad"]
    duz = [(q.get("tarz") or f["tarz"]) != "masal" for q in f["sahneler"]]
    tam = BOY[f["bicim"]]
    kisa = min(tam)
    boylar = [(round(tam[0] * o / kisa / 2) * 2, round(tam[1] * o / kisa / 2) * 2) for o in (1080, 720, 540, 432, 360)]
    # her sahneden bir resim: hızlı kontrol için
    for i, sc in enumerate(sahneler):
        ayar(sc, duz[i], *boylar[1], 12 if duz[i] else 24, is_["motor"])
        sc.frame_set(max(1, round(sc.frame_end * 0.55)))
        yol = f"{ad}-sahne-{i + 1}.png"
        mt.resim(os.path.join(k, yol))
        s["dosyalar"].append(yol)
    if not is_.get("video"):
        return
    n = [sc.frame_end for sc in sahneler]
    with tempfile.TemporaryDirectory(prefix="evren-film-") as g:
        orn = lambda i, b: 9 if duz[i] else (24, 20, 16, 12, 10)[b]  # noqa: E731
        sure = []                                        # orta boyda ölçülür, öteki boylar piksel sayısından kestirilir
        for i, sc in enumerate(sahneler):
            ayar(sc, duz[i], *boylar[2], orn(i, 2), is_["motor"])
            m = min(n[i], n[i] // 2 + 1)
            mt.resim(os.path.join(g, "olcum.png"), m)
            sure.append(mt.resim(os.path.join(g, "olcum.png"), min(n[i], m + 1)))
        for b, (en, boy) in enumerate(boylar):
            is_yuku = [en * boy * orn(i, b) / (boylar[2][0] * boylar[2][1] * orn(i, 2)) for i in range(len(n))]
            top = sum(t * (0.25 + 0.75 * y) * k for t, y, k in zip(sure, is_yuku, n))
            adim = 1 if top <= is_["butce"] else 2
            if top / adim <= is_["butce"]:
                break
        else:
            adim = min(4, math.ceil(top / is_["butce"]))
            s["uyari"].append("Bilgisayar yavaş çizdiği için video düşük kare hızıyla hazırlandı.")
        if boy != boylar[0][1] and boy != boylar[1][1]:
            s["uyari"].append(f"Süre sınırına sığması için video {en}x{boy} çizildi.")
        print(f"Film çiziliyor: {sum(n)} kare, {en}x{boy}, her {adim} karede bir, yaklaşık {top / adim / 60:.1f} dakika", flush=True)
        kareler, t0 = [], time.time()
        for i, sc in enumerate(sahneler):
            sc.render.image_settings.compression = 3     # geçici kareler hızlı yazılsın
            ayar(sc, duz[i], en, boy, orn(i, b), is_["motor"])
            for q in range(1, n[i] + 1):
                if (q - 1) % adim == 0:
                    yol = f"{len(kareler):05d}.png"
                    mt.resim(os.path.join(g, yol), q)
                kareler.append(yol)
        s["bilgi"] = {"kare": sum(n), "boy": [en, boy], "cizim_sn": round(time.time() - t0), "adim": adim}
        birlestir(f, g, kareler, n, en, boy, os.path.join(k, ad + ".mp4"))
    s["dosyalar"].append(ad + ".mp4")


def _serit(sc):
    e = sc.sequence_editor or sc.sequence_editor_create()
    return e.strips if hasattr(e, "strips") else e.sequences


def sesler(f, ser, n):
    b = 0
    for q, k in zip(f["sahneler"], n):
        for m in q.get("metin") or []:
            if m.get("ses"):
                ser.new_sound(f"Ses {m['soz'][:24]}", m["ses"], 3, 1 + b + round(m["a"] * FPS))
        b += k
    if f.get("muzik"):
        z = ser.new_sound("Müzik", f["muzik"], 5, 1)
        z.volume = 0.18 if any(m.get("ses") for q in f["sahneler"] for m in q.get("metin") or []) else 0.6


def _film_sahnesi(ad, n, en, boy):
    sc = bpy.data.scenes.new(ad)
    sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, sum(n)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = en, boy, 100
    sc.view_settings.view_transform = "Standard"
    return sc


def birlestir(f, g, kareler, n, en, boy, yol):
    sc = _film_sahnesi("Birleştirme", n, en, boy)
    bpy.context.window.scene = sc
    ser = _serit(sc)
    z = ser.new_image("Kareler", os.path.join(g, kareler[0]), 1, 1)
    for x in kareler[1:]:
        z.elements.append(x)
    sesler(f, ser, n)
    mt._tur(sc, True)
    sc.render.ffmpeg.audio_codec = "AAC"
    sc.render.ffmpeg.audio_bitrate = 192
    sc.render.use_file_extension, sc.render.filepath, sc.render.use_sequencer = False, yol, True
    bpy.ops.render.render(animation=True, scene=sc.name)
    bpy.context.window.scene = next(s for s in bpy.data.scenes if s is not sc)
    bpy.data.scenes.remove(sc)


def film_seridi(f, sahneler, en, boy):
    """Blender'da açılınca bütün filmi sırayla oynatan ve çizdiren sahne."""
    n = [sc.frame_end for sc in sahneler]
    sc = _film_sahnesi("Film", n, en, boy)
    ser, b = _serit(sc), 1
    for i, q in enumerate(sahneler):
        ser.new_scene(q.name, q, 1, b)
        b += n[i]
    sesler(f, ser, n)
    for y in bpy.data.sounds:
        y.pack()
    return sc


def film(is_, s):
    f = is_["film"]
    sahneler = kur(f)
    for i, sc in enumerate(sahneler):
        ayar(sc, (f["sahneler"][i].get("tarz") or f["tarz"]) != "masal", *BOY[f["bicim"]], 12 if (f["sahneler"][i].get("tarz") or f["tarz"]) != "masal" else 48, is_["motor"])
        sc.frame_set(1)
    fs = film_seridi(f, sahneler, *BOY[f["bicim"]])
    bpy.context.window.scene = sahneler[0]
    mt.kaydet(mt.klasor_yolu(is_["klasor"], is_["ad"], ".blend"))
    s["dosyalar"].append(is_["ad"] + ".blend")
    bpy.data.scenes.remove(fs)
    s["sahneler"] = [{"sure": round(q["T"], 1), "nesne": len(sc.objects)} for q, sc in zip(f["sahneler"], sahneler)]
    filmi_ciz(is_, s, f, sahneler)
