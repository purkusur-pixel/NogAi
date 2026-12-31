"""Kaynak kodda sık görülen güvenlik hatalarını arar. Yalnızca okur, gizli değerleri yazdırmaz."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from evren_sdk import girdi_yolu

ATLA = {".git", "node_modules", "venv", ".venv", "dist", "build", "__pycache__", "bin", "obj", ".next", "ciktilar", "site-packages", "vendor"}
WEB = {".html", ".htm", ".cshtml", ".razor", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".mjs", ".ejs"}
PY, CS, PHP = {".py"}, {".cs", ".cshtml", ".razor"}, {".php"}
KOD = WEB | PY | CS | PHP
AYAR = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".config", ".xml"}
SQL = r"(SELECT\s.+\sFROM|INSERT\s+INTO|UPDATE\s+\S+\s+SET|DELETE\s+FROM)\b"
# (önem, uzantılar, desen, açıklama)
KURAL = [
    ("YÜKSEK", KOD | AYAR, r"(AKIA[0-9A-Z]{16}|\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}|AIza[0-9A-Za-z_-]{35}|xox[abp]-[0-9A-Za-z-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY)", "kodda gerçek anahtar gibi görünen değer"),
    ("YÜKSEK", KOD | AYAR, r"(?i)\b\w*(password|passwd|parola|sifre|secret|api_?key|token)\w*[\"']?\s*[:=]\s*[\"'](?!\s*[\"'])(?!.*(\$\{|\{\{|<|os\.environ|getenv|process\.env|example|ornek|örnek|changeme|xxx|\.\.\.))[^\"'\s]{8,}[\"']", "kodda parola veya anahtar olabilir"),
    ("YÜKSEK", PY, r"f[\"'].*" + SQL + r".*\{", "SQL içine değişken yazılmış; parametre kullanın"),
    ("YÜKSEK", KOD, r"[\"'].*" + SQL + r"[^\"']*[\"']\s*(\+|%|\.format\()", "SQL metni birleştirilmiş; parametre kullanın"),
    ("YÜKSEK", WEB | CS, r"^(?!.*FromSql(Interpolated)?\().*(\$\"|`).*" + SQL + r".*\{", "SQL içine değişken yazılmış; parametre kullanın"),
    ("YÜKSEK", PY, r"(?<![\w.])(eval|exec)\s*\((?!\s*[\"'][^\"']*[\"']\s*\))", "eval/exec: dışarıdan gelen veri kod olarak çalışabilir"),
    ("YÜKSEK", WEB, r"(?<![\w.])eval\s*\(|new\s+Function\s*\(", "eval: dışarıdan gelen veri kod olarak çalışabilir"),
    ("YÜKSEK", PY, r"shell\s*=\s*True|os\.(system|popen)\s*\(", "kabuk komutu; kullanıcı girdisi karışırsa komut çalıştırılabilir"),
    ("YÜKSEK", PY, r"\b(c?[pP]ickle|dill|joblib)\.loads?\s*\(|yaml\.load\s*\((?!.*Safe)", "güvenilmeyen dosyada kod çalıştırabilir (yaml için safe_load)"),
    ("YÜKSEK", PY, r"verify\s*=\s*False|_create_unverified_context", "sertifika denetimi kapalı"),
    ("YÜKSEK", WEB, r"rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED", "sertifika denetimi kapalı"),
    ("ORTA", WEB, r"\.(innerHTML|outerHTML)\s*\+?=(?!=)(?!\s*[\"'`][^$+]*[\"'`]\s*;?\s*$)|insertAdjacentHTML|document\.write\(|dangerouslySetInnerHTML|v-html", "ham HTML yazılıyor; kullanıcı verisi varsa XSS"),
    ("ORTA", WEB | CS, r"@?Html\.Raw\(|\{\{\s*[^}]*\|\s*safe\s*\}\}|<%-(?!\s*include)", "şablonun kaçış işlevi atlanmış"),
    ("ORTA", PY, r"mark_safe\(|\|\s*safe\b|autoescape\s*=\s*False|render_template_string\(", "şablonun kaçış işlevi atlanmış"),
    ("ORTA", PY, r"(?i)\bdebug\s*=\s*True", "hata ayıklama açık; yayında kapalı olmalı"),
    ("ORTA", KOD, r"(?i)Access-Control-Allow-Origin[\"'\s:,]+\*|allow_origins\s*=\s*\[\s*[\"']\*|AllowAnyOrigin\(|origin\s*:\s*[\"']\*", "CORS her siteye açık"),
    ("ORTA", KOD, r"(?i)\b(md5|sha1)\b.*(pass|parola|sifre|şifre)|(pass|parola|sifre|şifre).*\b(md5|sha1)\b", "parola için zayıf özet; argon2, bcrypt veya scrypt"),
    ("ORTA", WEB, r"(?i)localStorage\.setItem\(\s*[\"'`]\w*(token|jwt|session|auth)", "oturum anahtarı localStorage'da; httpOnly çerez kullanın"),
    ("ORTA", KOD, r"(?i)(httponly|secure)\s*[:=]\s*false", "çerez koruması kapalı"),
    ("ORTA", PY, r"csrf_exempt|WTF_CSRF_ENABLED\s*=\s*False", "CSRF koruması kapatılmış"),
    ("ORTA", PHP, r"\$_(GET|POST|REQUEST|COOKIE)\[[^\]]+\].*(query|exec|system|include|echo)|(query|exec|system|include|echo).*\$_(GET|POST|REQUEST|COOKIE)", "istek verisi denetlenmeden kullanılıyor"),
    ("DÜŞÜK", PY, r"extractall\(", "arşiv klasör dışına yazabilir; yolları denetleyin"),
    ("DÜŞÜK", KOD, r"(?i)(print|console\.log|logger?\.\w+)\(.*\b(password|parola|sifre|token|secret)\b", "gizli bilgi günlüğe yazılıyor olabilir"),
]
KURAL = [(o, u, re.compile(d), a) for o, u, d, a in KURAL]


def _git(kok: Path, *a: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace").stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def guvenlik_tara(klasor: str = ".") -> str:
    """Klasördeki kodu tarar; önem sırasıyla dosya:satır listesi verir. Bulunan gizli değer yazılmaz."""
    kok = girdi_yolu(klasor)
    dosyalar = [kok] if kok.is_file() else [p for p in sorted(kok.rglob("*")) if p.is_file() and not ATLA & set(p.relative_to(kok).parts[:-1])]
    taban = kok.parent if kok.is_file() else kok
    bulgu, taranan = {"YÜKSEK": [], "ORTA": [], "DÜŞÜK": []}, 0
    for p in dosyalar:
        uz = p.suffix.lower()
        if uz not in KOD | AYAR or ".min." in p.name or p.name.endswith("lock.json") or p.stat().st_size > 1_000_000:
            continue
        taranan += 1
        for i, s in enumerate(p.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            if len(s) > 2000 or s.lstrip().startswith(("#", "//", "*")):
                continue
            for onem, uzantilar, desen, aciklama in KURAL:
                if uz in uzantilar and desen.search(s):
                    satir = f"{p.relative_to(taban).as_posix()}:{i} {aciklama}"
                    if satir not in bulgu[onem]:
                        bulgu[onem].append(satir)
                    break
    if not kok.is_file():
        izlenen = [x for x in _git(kok, "ls-files").splitlines() if re.search(r"(^|/)\.env(\.(?!example|ornek|sample|template)\w+)?$|\.(pem|key|pfx|p12)$", x)]
        bulgu["YÜKSEK"] += [f"{x} git'e eklenmiş; anahtarı yenileyin, sonra dosyayı çıkarın" for x in izlenen]
        if (kok / ".env").exists() and (kok / ".git").exists() and not _git(kok, "check-ignore", ".env").strip() and ".env" not in izlenen:
            bulgu["ORTA"].append(".env .gitignore içinde değil")
    toplam = sum(map(len, bulgu.values()))
    out = [f"{taranan} dosya tarandı, {toplam} aday bulgu. Her adayı kodu okuyup doğrulayın; desen taraması yetki ve mantık hatalarını görmez."]
    for onem, l in bulgu.items():
        if l:
            out.append(f"{onem} ({len(l)})\n" + "\n".join("- " + x for x in l[:40]) + (f"\n- ... {len(l) - 40} tane daha" if len(l) > 40 else ""))
    return "\n\n".join(out)
