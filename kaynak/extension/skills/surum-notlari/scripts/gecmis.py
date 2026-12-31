"""Git geçmişini sürüm notu yazmaya uygun biçimde okur. Depoda hiçbir şeyi değiştirmez."""
from __future__ import annotations

import re
import shutil
import subprocess
from collections import defaultdict

from evren_sdk import girdi_yolu

BASLIK = {"feat": "Yeni", "fix": "Düzeltme", "perf": "Hız", "security": "Güvenlik", "revert": "Geri alma", "docs": "Belge", "refactor": "İç düzen", "test": "Test", "chore": "Bakım", "build": "Derleme", "ci": "Derleme", "style": "Biçim"}
IC = {"Belge", "İç düzen", "Test", "Bakım", "Derleme", "Biçim"}


def _git(depo, *a: str) -> str:
    g = shutil.which("git")
    if not g:
        raise RuntimeError("Git kurulu değil. https://git-scm.com adresinden kurabilirsiniz.")
    # Depodaki ayarlar program başlatamasın: dosya izleyici, sayfalayıcı, dış fark aracı ve imza denetimi kapalı.
    s = subprocess.run([g, "--no-pager", "-c", "core.fsmonitor=false", "-c", "core.pager=cat", "-c", "log.showSignature=false", "-c", "core.quotepath=false", *a], cwd=depo, capture_output=True, stdin=subprocess.DEVNULL, timeout=120,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if s.returncode:
        h = s.stderr.decode("utf-8", "replace").strip()
        raise ValueError("Bu klasör bir Git deposu değil." if "not a git repository" in h else f"Git: {h[-300:]}")
    return s.stdout.decode("utf-8", "replace")


def _ref(s: str) -> str:
    if s.startswith("-") or not re.fullmatch(r"[\w./@^~+-]{1,200}", s):
        raise ValueError(f"Sürüm veya dal adı geçersiz: {s}")
    return s


def git_gecmisi(depo: str = ".", baslangic: str = "", bitis: str = "HEAD", tarihten: str = "", en_cok: int = 300) -> str:
    d = girdi_yolu(depo)
    if not d.is_dir():
        raise ValueError("Depo klasörünü verin.")
    _git(d, "rev-parse", "--git-dir")
    bitis = _ref(bitis or "HEAD")
    if tarihten and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", tarihten):
        raise ValueError("tarihten YYYY-AA-GG biçiminde olmalı.")
    if not baslangic and not tarihten:
        try:
            baslangic = _git(d, "describe", "--tags", "--abbrev=0", bitis).strip()
            if _git(d, "rev-parse", baslangic + "^{commit}") == _git(d, "rev-parse", bitis + "^{commit}"):    # etiket tam uçtaysa bir önceki sürümden başlat
                baslangic = _git(d, "describe", "--tags", "--abbrev=0", bitis + "^").strip()
        except ValueError:
            baslangic = ""
    en_cok = max(1, min(int(en_cok), 1000))
    a = [f"-n{en_cok + 1}", "--no-merges", "--no-ext-diff", "--no-textconv", "--shortstat", "--date=short", "--format=%x1e%h%x1f%ad%x1f%an%x1f%s%x1f%b%x1d"] + ([f"--since={tarihten} 00:00"] if tarihten else [])
    m = _git(d, "log", *a, f"{_ref(baslangic)}..{bitis}" if baslangic else bitis, "--")
    k = [x for x in m.split("\x1e") if x.strip()]
    if not k:
        return f"{baslangic or tarihten or 'başlangıç'} ile {bitis} arasında değişiklik yok."
    gr = defaultdict(list)
    for x in k[:en_cok]:
        b, _, ist = x.partition("\x1d")
        h, t, _y, konu, govde = b.split("\x1f", 4)
        c = re.match(r"(\w+)(?:\(([^)]*)\))?(!)?:\s*(.+)", konu)
        ad = BASLIK.get(c[1].lower(), "Diğer") if c else "Diğer"
        kirik = bool(c and c[3]) or "BREAKING CHANGE" in govde
        govde = " ".join(re.sub(r"^(?:Co-authored-by|Signed-off-by|Change-Id|Reviewed-by|[\w-]+-Session):.*$", "", govde, flags=re.M | re.I).split())[:300]
        gr[ad].append(f"- {h} {t} {konu}" + (" [UYUMU BOZUYOR]" if kirik else "") + (f" ({' '.join(ist.split())})" if ist.strip() else "") + (f"\n  {govde}" if govde else ""))
    s = [f"Aralık: {baslangic or tarihten or 'ilk değişiklik'} → {bitis}, {min(len(k), en_cok)} değişiklik" + (f" (ilk {en_cok}; daha fazlası var)" if len(k) > en_cok else "")]
    for ad in sorted(gr, key=lambda x: (x in IC, x == "Diğer", x)):
        s += ["", f"## {ad} ({len(gr[ad])})" + (" · kullanıcıyı genelde ilgilendirmez" if ad in IC else ""), *gr[ad]]
    return "\n".join(s)
