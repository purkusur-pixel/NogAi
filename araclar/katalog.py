"""paketler/*.evrenskill dosyalarından katalog.json üretir.

katalog.py            katalog.json dosyasını yazar
katalog.py --denetle  yalnızca paketleri denetler (birleştirme isteklerinde)

Paketlerdeki kod çalıştırılmaz; dosyalar yalnızca okunur.
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KIMLIK = re.compile(r"[a-z0-9][a-z0-9-]{0,47}")
ANAHTAR = re.compile(rb"(sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AIza[\w-]{30,}|AKIA[A-Z0-9]{16}|hf_[A-Za-z0-9]{30,}|cf(?:ut|at|k)_[A-Za-z0-9]{30,}|key_[0-9a-f]{60,}|\d{8,10}:AA[\w-]{33}|-----BEGIN [A-Z ]*PRIVATE KEY)")
EN_COK = 100 * 1024 * 1024


def surum(s):
    return tuple(int(x) for x in (re.findall(r"\d+", s) + ["0"] * 3)[:3])


def aciklama(metin):
    m = re.search(r'^description:\s*(.+)$', metin, re.M)
    d = m[1].strip() if m else ""
    return json.loads(d) if d.startswith('"') and d.endswith('"') else d.strip("'")


def oku(f):
    with zipfile.ZipFile(f) as z:
        bilgi = [b for b in z.infolist() if not b.is_dir()]
        if sum(b.file_size for b in bilgi) > EN_COK:
            raise ValueError("açılmış boyutu 100 MB sınırını aşıyor")
        adlar = [b.filename for b in bilgi]
        if any(a.startswith("/") or ".." in a.split("/") or "\\" in a or ":" in a for a in adlar):
            raise ValueError("klasör dışına çıkan dosya yolu var")
        kokler = {a.split("/")[0] for a in adlar}
        if len(kokler) != 1:
            raise ValueError("pakette tek skill klasörü olmalı")
        kimlik = kokler.pop()
        if not KIMLIK.fullmatch(kimlik) or f"{kimlik}/SKILL.md" not in adlar or f"{kimlik}/skill.json" not in adlar:
            raise ValueError("SKILL.md veya skill.json yok ya da klasör adı uygun değil")
        for a in adlar:
            if ANAHTAR.search(z.read(a)):
                raise ValueError(f"{a} içinde anahtara benzeyen metin var")
        j = json.loads(z.read(f"{kimlik}/skill.json").decode("utf-8-sig"))
        md = z.read(f"{kimlik}/SKILL.md").decode("utf-8-sig")
    s = str(j.get("surum", ""))
    if not re.fullmatch(r"\d+\.\d+\.\d+", s):
        raise ValueError("skill.json içindeki surum 1.2.3 biçiminde olmalı")
    return {"id": kimlik, "baslik": str(j.get("baslik") or kimlik), "aciklama": aciklama(md), "yazar": str(j.get("yazar", "")),
            "simge": str(j.get("simge", "")), "surum": s, **({"yenilik": str(j["yenilik"])[:300]} if j.get("yenilik") else {}), "dosya": f"paketler/{f.name}", "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}


def main():
    en_yeni, hatalar = {}, []
    for f in sorted((KOK / "paketler").glob("*")):
        if f.name.startswith("."):
            continue
        try:
            if f.suffix != ".evrenskill" or not re.fullmatch(r"[\w.-]+", f.name, re.A):
                raise ValueError("dosya adı yalnızca harf, rakam, nokta ve tire içermeli, .evrenskill ile bitmeli")
            p = oku(f)
        except Exception as e:
            hatalar.append(f"{f.name}: {e}")
            continue
        eski = en_yeni.get(p["id"])
        if eski and eski["surum"] == p["surum"]:
            hatalar.append(f"{f.name}: {p['id']} {p['surum']} zaten var, sürümü artırın")
        elif not eski or surum(p["surum"]) > surum(eski["surum"]):
            en_yeni[p["id"]] = p
    for h in hatalar:
        print("HATA", h)
    if hatalar:
        return 1
    print(f"{len(en_yeni)} paket uygun")
    if "--denetle" not in sys.argv:
        k = {}
        u = KOK / "uygulama.json"
        if u.exists():
            k["uygulama"] = json.loads(u.read_text(encoding="utf-8"))
        k["paketler"] = [en_yeni[i] for i in sorted(en_yeni)]
        (KOK / "katalog.json").write_text(json.dumps(k, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
