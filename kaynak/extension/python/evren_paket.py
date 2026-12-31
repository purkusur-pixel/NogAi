"""Skill paketleme, paket açma ve kütüphane denetimi.

.evrenskill dosyası sıradan bir zip'tir: içinde SKILL.md ve isteğe bağlı skill.json bulunur.
"""
from __future__ import annotations

import ast
import importlib.metadata as md
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evren_donustur import GIZLI_DEGER, _gizliler, _riskler, slug  # noqa: E402

EN_COK_DOSYA, EN_COK_BOYUT = 3000, 300 * 1024 * 1024
ATLA_DIZIN = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".idea", ".vscode", ".pytest_cache"}


def _atla(goreli: Path) -> bool:
    ad = goreli.name.lower()
    return any(p in ATLA_DIZIN for p in goreli.parts) or ad == ".env" or (
        ad.startswith(".env.") and ad != ".env.example") or ad.endswith((".pyc", ".evrenskill"))


def _skill_dosyalari(kok: Path):
    for p in sorted(kok.rglob("*")):
        if p.is_file() and not p.is_symlink() and not _atla(p.relative_to(kok)):
            yield p


def denetle(kok: Path) -> dict:
    """Paylaşmadan veya etkinleştirmeden önce gösterilecek bulgular."""
    gizli, risk, dosyalar = [], set(), []
    for p in _skill_dosyalari(kok):
        g = p.relative_to(kok).as_posix()
        dosyalar.append({"yol": g, "boyut": p.stat().st_size})
        if p.stat().st_size > 2_000_000:
            continue
        if p.suffix == ".py":
            try:
                agac = ast.parse(p.read_text(encoding="utf-8-sig", errors="replace"))
            except SyntaxError:
                continue
            gizli += [f"{g}:{n.lineno}" for _, n in _gizliler(agac)]
            risk.update(_riskler(agac))
        elif p.suffix.lower() in (".json", ".md", ".txt", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".js", ".ts", ".sh", ".ps1", ".bat"):
            for i, s in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if any(GIZLI_DEGER.match(k) for k in re.findall(r"[\w:-]{16,}", s)):
                    gizli.append(f"{g}:{i}")
            if p.suffix.lower() in (".js", ".ts", ".sh", ".ps1", ".bat"):
                risk.add("Python dışı betik içeriyor")
    return {"gizli": sorted(set(gizli)), "riskler": sorted(risk), "dosyalar": dosyalar}


def paketle(kok: Path, hedef: Path) -> dict:
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED) as z:
        for p in _skill_dosyalari(kok):
            z.write(p, f"{kok.name}/{p.relative_to(kok).as_posix()}")
    return {"yol": str(hedef), "boyut": hedef.stat().st_size}


def ac(kaynak: Path, gecici: Path) -> dict:
    """Zip'i veya klasörü geçici yere alır ve içindeki skill'leri listeler."""
    gecici.mkdir(parents=True, exist_ok=True)
    if kaynak.is_dir():
        for p in _skill_dosyalari(kaynak):
            h = gecici / kaynak.name / p.relative_to(kaynak)
            h.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, h)
    else:
        with zipfile.ZipFile(kaynak) as z:
            bilgiler = [b for b in z.infolist() if not b.is_dir()]
            if len(bilgiler) > EN_COK_DOSYA or sum(b.file_size for b in bilgiler) > EN_COK_BOYUT:
                raise SystemExit("Paket çok büyük.")
            kok = gecici.resolve()
            for b in bilgiler:
                ad = b.filename.replace("\\", "/")
                h = (kok / ad).resolve()
                if kok not in h.parents or ":" in ad:
                    raise SystemExit(f"Paket güvenli değil: '{b.filename}' klasör dışına çıkıyor.")
                if (b.external_attr >> 16) & 0o170000 == 0o120000 or _atla(Path(ad)):
                    continue
                h.parent.mkdir(parents=True, exist_ok=True)
                with z.open(b) as k, open(h, "wb") as o:
                    shutil.copyfileobj(k, o)
    skiller = []
    for m in sorted(gecici.rglob("SKILL.md")) + sorted(gecici.rglob("skill.md")):
        if m.parent not in [Path(s["klasor"]) for s in skiller]:
            on = on_madde(m.read_text(encoding="utf-8-sig", errors="replace"))
            ad = m.parent.name if m.parent != gecici else kaynak.stem
            skiller.append({"klasor": str(m.parent), "id": slug(on.get("name") or ad),
                            "aciklama": on.get("description", "")})
    py = [] if skiller else [str(p) for p in sorted(gecici.rglob("*.py"))][:60]
    return {"skiller": skiller, "py": py}


def on_madde(metin: str) -> dict:
    """SKILL.md başındaki YAML'dan düz anahtarları okur (blok metinler dahil)."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", metin.replace("\r\n", "\n"), re.S)
    out: dict = {}
    if not m:
        return out
    anahtar = None
    for satir in m[1].split("\n"):
        k = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", satir)
        if k:
            anahtar, d = k[1], k[2].strip()
            if d[:1] == '"':
                try:
                    d = json.loads(d)
                except ValueError:
                    d = d.strip('"')
            elif d[:1] == "'":
                d = d.strip("'").replace("''", "'")
            out[anahtar] = "" if d in (">", "|", ">-", "|-") else d
        elif anahtar and satir.startswith((" ", "\t")):
            out[anahtar] = (str(out[anahtar]) + " " + satir.strip()).strip()
    return out


def eksikler(gereksinimler: list, kutuphane: str) -> list:
    yollar = [kutuphane] + sys.path if kutuphane else sys.path
    kurulu = {re.sub(r"[-_.]+", "-", (d.metadata["Name"] or "")).lower() for d in md.distributions(path=yollar)}
    out = []
    for g in gereksinimler:
        ad = re.match(r"^[A-Za-z0-9._-]+", g.strip())
        if ad and re.sub(r"[-_.]+", "-", ad[0]).lower() not in kurulu:
            out.append(g)
    return out


def main() -> None:
    i = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    e = i["eylem"]
    if e == "denetle":
        s = denetle(Path(i["klasor"]))
    elif e == "paketle":
        s = paketle(Path(i["klasor"]), Path(i["hedef"]))
    elif e == "ac":
        s = ac(Path(i["kaynak"]), Path(i.get("gecici") or tempfile.mkdtemp(prefix="evren-")))
    elif e == "eksik":
        s = {"eksik": eksikler(i["gereksinimler"], i.get("kutuphane") or "")}
    else:
        raise SystemExit("Bilinmeyen eylem")
    sys.stdout.write(json.dumps(s, ensure_ascii=False))


if __name__ == "__main__":
    main()
