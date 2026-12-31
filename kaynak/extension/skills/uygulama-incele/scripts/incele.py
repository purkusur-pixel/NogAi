"""Uygulama inceleme: rea komutlarıyla durağan (çalıştırmadan) inceleme. İncelenen program hiçbir zaman çalıştırılmaz."""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from collections import Counter
from pathlib import Path

import evren_node
from evren_sdk import cikti_yolu, girdi_yolu

AD, KILIT, MB = "rea", Path(__file__).resolve().parent.parent / "kilit", 260
TURLER = {"endpoint": "Bağlandığı adresler", "ipc-channel": "Pencere ile ana program arasındaki kanallar (IPC)", "browser-window": "Açtığı pencereler",
          "electron-main": "Ana program dosyası", "electron-preload": "Önyükleme dosyaları", "electron-renderer": "Pencere sayfaları", "native-addon": "Derlenmiş ekler",
          "worker": "Arka plan işleri", "storage": "Sakladığı veriler", "javascript-module": "Kullandığı kütüphaneler"}


def hazirla() -> str:
    evren_node.paket_kur(AD, KILIT, MB)
    return "rea hazır. İncelenecek uygulamanın yolunu yazmanız yeterli."


def kaldir() -> str:
    return "rea silindi." if evren_node.paket_kaldir(AD) else "Silinecek dosya yok."


def _rea(*arg, sure: int = 900, kanit: bool = False) -> dict:
    """rea komutu; dönen kanıt kaydı. kanit: büyük sonuç dosya üzerinden alınır."""
    y = evren_node.paket(AD, KILIT)
    if not y:
        raise RuntimeError("rea henüz inmedi. Ayarlar > Skill'ler > Uygulama inceleme satırındaki kutuyu işaretleyin.")
    with tempfile.TemporaryDirectory(prefix="nogai-rea-", ignore_cleanup_errors=True) as g:
        ek = ["--detail", "summary", "--evidence_output", str(Path(g) / "k.json")] if kanit else []
        s = evren_node.kos([y / "rea-agents" / _giris(y), *arg, *ek, "--no-retain", "--json"], klasor=Path(g), sure=sure, XDG_CACHE_HOME=g, XDG_CONFIG_HOME=g,
                           satir=lambda m: evren_node.bildir(json.loads(m)["rea_progress"]["message"]) if m.startswith('{"rea_progress"') and '"sequence":1}' in m else None)
        try:
            d = json.loads(s.stdout)
        except ValueError:
            raise RuntimeError("rea beklenmeyen yanıt verdi: " + (s.stderr or s.stdout).strip()[-600:]) from None
        if d.get("code") and d.get("message"):
            ay = "; ".join(str(i.get("message")) for i in (d.get("details") or {}).get("issues") or [])
            raise RuntimeError(f"rea bu dosyayı inceleyemedi: {d['message']} {ay}".strip())
        if kanit:
            return json.loads((Path(g) / "k.json").read_text("utf-8"))["records"][0]["normalized_result"]
        if "normalized_result" not in d:
            raise RuntimeError("Sonuç çok büyük olduğu için alınamadı. Daha küçük bir dosya veya alt klasör verin.")
        return d["normalized_result"]


def _giris(y: Path) -> str:
    b = json.loads((y / "rea-agents" / "package.json").read_text("utf-8"))["bin"]
    return b if isinstance(b, str) else b["rea"]


def _hedef(yol: str) -> tuple[Path, bool]:
    """Yol ve JavaScript/Electron uygulaması olup olmadığı. Kurulu Electron uygulamasında asıl kod resources/app.asar'dadır."""
    p = girdi_yolu(yol)
    kok = p.parent if p.is_file() and p.suffix.lower() in (".exe", "") else p
    if kok.is_dir() and not (kok / "package.json").is_file():
        for ic in ("resources/app.asar", "resources/app", "Contents/Resources/app.asar", "Contents/Resources/app"):
            if (kok / ic).exists():
                return kok / ic, True
    return p, (p.is_dir() and (p / "package.json").is_file()) or p.suffix.lower() == ".asar"


def _yer(o: dict) -> str:
    v = ((o.get("evidence") or {}).get("location") or {}).get("value") or {}
    return f"{v['source']}:{v['start']['line']}" if v.get("source") and v.get("start") else str(v.get("path") or "")


def _js(p: Path) -> tuple[dict, dict]:
    """{tür: {ad: yer}} ve sayılar."""
    r = _rea("analyze-javascript-application", str(p), "--semantic-analysis", "structure-only", kanit=True)
    bul: dict[str, dict[str, str]] = {}
    for n in r["graph"]["nodes"]:
        for o in n["observations"]:
            oz = o.get("properties") or {}
            ad = str(oz.get("value") or oz.get("channel") or o.get("label") or "")
            if n["kind"] == "javascript-module":
                if oz.get("resolution_status") != "external":
                    continue
                ad = str(oz.get("specifier") or oz.get("declared_specifier") or ad)
            if ad:
                bul.setdefault(n["kind"], {}).setdefault(ad[:300], _yer(o))
    return bul, r


def uygulama_incele(yol: str, en_cok: int = 40) -> str:
    p, js = _hedef(yol)
    en_cok = max(5, min(int(en_cok), 200))
    if js:
        bul, r = _js(p)
        s, st = [f"# {p.name}", "", "JavaScript/Electron uygulaması. Çalıştırılmadan, dosyalarından okundu."], r["statistics"]
        s.append(f"{st['relevant_files']} ilgili dosya, {st['parsed_javascript_files']} JavaScript dosyası çözümlendi" + (f", {st['parse_failures']} dosya okunamadı" if st["parse_failures"] else "") + ".")
        for t, ad in TURLER.items():
            if b := bul.get(t):
                s += ["", f"## {ad} ({len(b)})", *[f"- {k}  ({v})" for k, v in sorted(b.items())[:en_cok]]]
                if len(b) > en_cok:
                    s.append(f"- ... {len(b) - en_cok} tane daha (tamamı kayıt dosyasında)")
        if s[-1].endswith("."):
            s += ["", "Adres, pencere veya kanal bulunamadı. Kod paketlenmiş ya da karıştırılmış olabilir."]
        kayit = {"dosya": str(p), "bulgular": bul, "sayilar": st, "sinirlar": r.get("limitations")}
    else:
        if p.is_dir():
            raise ValueError("Klasörde package.json yok. Tek bir program dosyası (exe, dll, apk, so) veya uygulamanın kurulu olduğu klasörü verin.")
        r = _rea("inspect-artifact", str(p), "--detail", "complete")
        s, kayit = [f"# {p.name}", "", f"Biçim: {r['subject']['root_format']} · {p.stat().st_size / 10**6:.1f} MB · SHA-256 {r['subject']['root_sha256']}"], r
        for a in r["substeps"]:
            n = (a.get("evidence") or {}).get("normalized_result") or {}
            if a["operation"] == "inventory_artifact" and len(n.get("occurrences") or []) > 1:
                y = [str(o.get("path") or o.get("logical_path") or "") for o in n["occurrences"]]
                y = [x for x in y if x]
                s += ["", f"## İçindeki dosyalar ({len(y)})", "Türlere göre: " + ", ".join(f"{k or 'uzantısız'} {v}" for k, v in Counter(Path(x).suffix.lower() for x in y).most_common(12)), *[f"- {x}" for x in y[:en_cok]]]
        s += _sertlik(p)
        if r.get("next_probes"):
            s += ["", "Dosyadaki yazıları görmek için uygulama_metinleri, yayımlama açıkları için uygulama_acik_denetle kullanılabilir."]
    y = cikti_yolu(f"{p.stem}-inceleme", "json")
    y.write_text(json.dumps(kayit, ensure_ascii=False, indent=1), "utf-8")
    return "\n".join(s) + f"\n\nAyrıntılı kayıt: {y.name}\nBu liste yalnızca dosyada görünenlerdir; bir şeyin listede olmaması uygulamada olmadığını göstermez."


SERTLIK = {"pie": "Rastgele bellek yerleşimi (PIE)", "dynamic_base": "Rastgele bellek yerleşimi (ASLR)", "high_entropy_va": "Yüksek rastgelelikli bellek yerleşimi",
           "nx": "Veri alanında kod çalıştırma engeli (NX)", "nx_compat": "Veri alanında kod çalıştırma engeli (DEP)", "relro": "Bağlantı tablosu koruması (RELRO)",
           "stack_protector": "Yığın taşması koruması", "guard_cf": "Denetim akışı koruması (CFG)", "fortify": "Güçlendirilmiş kitaplık çağrıları (FORTIFY)",
           "force_integrity": "Zorunlu imza denetimi", "authenticode_present": "Dijital imza (varlığı, geçerliliği değil)", "debug_record_present": "Hata ayıklama kaydı"}
DURUM = {"enabled": "açık", "disabled": "kapalı", "partial": "kısmi", "unknown": "belirlenemedi", "present": "var", "absent": "yok"}


def _sertlik(p: Path) -> list[str]:
    try:
        r = _rea("inspect-binary-hardening", str(p))
    except RuntimeError:
        return []   # program dosyası değil (apk, arşiv, firmware)
    s = []
    for g in r.get("images") or []:
        if g.get("rows"):
            s += ["", f"## Korumalar ({g.get('format')}, {g.get('architecture') or 'mimari belirsiz'})"]
            s += [f"- {SERTLIK.get(x['property'], x['property'].replace('_', ' '))}: {DURUM.get(x['state'], x['state'])}" for x in g["rows"] if x["state"] != "not_applicable"]
    return s


DENETIM = {"javascript.source_map_sources": "Kaynak haritasında özgün kod", "javascript.source_maps": "Kaynak haritası dosyaları", "electron.run_as_node": "Electron: Node olarak çalıştırılabilme",
           "electron.asar_integrity": "Electron: paket bütünlüğü denetimi", "electron.only_load_from_asar": "Electron: yalnızca asar'dan yükleme", "electron.node_cli_inspect": "Electron: hata ayıklama seçenekleri",
           "packaging.extractable_payload": "Paketten açılabilen dosyalar", "native.debug_companions": "Hata ayıklama dosyaları", "text.credential_markers": "Kodda kalmış anahtar veya parola izi",
           "android.manifest": "Android bildirimi", "native.pdb_path": "Derleme yolu izi (PDB)", "native.hardening": "Derleme korumaları", "go.build_paths": "Go derleme yolları",
           "rust.dependency_metadata": "Rust bağımlılık bilgisi", "macho.hardened_runtime": "Mac güçlendirilmiş çalışma"}
SONUC = {"exposed": "AÇIK", "not_observed": "sorun görülmedi", "unknown": "belirlenemedi", "not_assessed": "bakılmadı"}
AGIR = {"high": "yüksek", "medium": "orta", "low": "düşük", "info": "bilgi"}


def uygulama_acik_denetle(yol: str) -> str:
    p, js = _hedef(yol)
    asil = girdi_yolu(yol)
    p = asil if js and asil.is_dir() else p     # Electron ayarları kurulu klasörden okunur
    r = _rea("audit-release-exposure", str(p))
    s = [f"# {p.name}: yayımlanan dosyada açıkta kalanlar", ""]
    for c in sorted(r["checks"], key=lambda c: list(SONUC).index(c["status"]) if c["status"] in SONUC else 9):
        s.append(f"- **{DENETIM.get(c['id'], c['id'])}**: {SONUC.get(c['status'], c['status'])}" + (f" ({AGIR.get(c['severity'], c['severity'])})" if c.get("severity") else ""))
        if c["status"] == "exposed":
            s += [f"  - Yer: {l['path']}" for l in c.get("locations", [])[:5] if l.get("path")] + ([f"  - Öneri (rea): {c['remediation']}"] if c.get("remediation") else [])
    return "\n".join(s) + "\n\nBu denetim yalnızca dosyada görünenleri bildirir; uygulamanın güvenli olduğunu kanıtlamaz."


def uygulama_metinleri(yol: str, ara: str = "", en_cok: int = 100) -> str:
    p = girdi_yolu(yol)
    if not p.is_file():
        raise ValueError("Tek bir dosya verin.")
    r = _rea("inspect-file-strings", str(p), kanit=True)
    m = [(x["offset"], x["value"]) for x in r["strings"]]
    if ara:
        try:
            d = re.compile(ara, re.I)
        except re.error:
            d = re.compile(re.escape(ara), re.I)
        m = [x for x in m if d.search(x[1])]
    en_cok = max(1, min(int(en_cok), 500))
    if not m:
        return "Eşleşen yazı bulunamadı."
    return f"{len(m)} yazı bulundu" + (f", ilk {en_cok} tanesi:" if len(m) > en_cok else ":") + "\n" + "\n".join(f"{o:#x}  {v[:240]}" for o, v in m[:en_cok])


def uygulama_karsilastir(eski: str, yeni: str) -> str:
    a, b = _hedef(eski), _hedef(yeni)
    if not (a[1] and b[1]):
        raise ValueError("Karşılaştırma JavaScript/Electron uygulamaları içindir: iki sürümün klasörünü veya .asar dosyasını verin.")
    x, y = _js(a[0])[0], _js(b[0])[0]
    s = ["# Sürüm farkı", "", f"Eski: {eski}", f"Yeni: {yeni}"]
    for t, ad in TURLER.items():
        if t == "browser-window":     # etiketi satır numarasıdır, her sürümde değişir
            continue
        e, k = sorted(set(y.get(t, {})) - set(x.get(t, {}))), sorted(set(x.get(t, {})) - set(y.get(t, {})))
        if e or k:
            s += ["", f"## {ad}", *[f"+ {i}  ({y[t][i]})" for i in e[:60]], *[f"- {i}  ({x[t][i]})" for i in k[:60]]]
    return "\n".join(s) if len(s) > 4 else "\n".join(s) + "\n\nAdres, kanal, pencere sayfası ve kütüphanelerde fark yok. Kodun içi değişmiş olabilir."
