"""Projedeki Python dosyalarının hangi modülleri istediğini ve hangilerinin eksik olduğunu bulur."""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

PAKET = {"cv2": "opencv-python", "sklearn": "scikit-learn", "PIL": "Pillow", "yaml": "PyYAML", "bs4": "beautifulsoup4", "docx": "python-docx", "pptx": "python-pptx", "dotenv": "python-dotenv", "fitz": "PyMuPDF", "skimage": "scikit-image",
         "serial": "pyserial", "dateutil": "python-dateutil", "Crypto": "pycryptodome", "win32com": "pywin32", "win32api": "pywin32", "jwt": "PyJWT", "MySQLdb": "mysqlclient", "psycopg2": "psycopg2-binary", "telegram": "python-telegram-bot", "discord": "discord.py", "OpenSSL": "pyOpenSSL", "usb": "pyusb", "wx": "wxPython", "github": "PyGithub", "faiss": "faiss-cpu"}
DENE = "import sys,json,importlib.util as u,importlib.metadata as m\nd=json.loads(sys.stdin.read());o=[]\nfor x in d['m']:\n try: v=u.find_spec(x) is not None\n except Exception: v=False\n if not v: o.append(x)\np=[]\nfor x in d['p']:\n try: m.version(x)\n except Exception: p.append(x)\nprint(json.dumps([o,p]))"


def importlar(f: Path) -> set[str]:
    try:
        t = f.read_text(encoding="utf-8-sig", errors="replace")[:2_000_000]
        if f.suffix.lower() == ".ipynb":
            t = "\n".join("".join(h.get("source", [])) for h in json.loads(t).get("cells", []) if h.get("cell_type") == "code")
            t = re.sub(r"(?m)^\s*[%!].*$", "pass", t)
        agac = ast.parse(t)
    except (OSError, ValueError, SyntaxError, RecursionError):
        return set()
    out = set()
    for d in ast.walk(agac):
        if isinstance(d, ast.Import):
            out |= {a.name.split(".")[0] for a in d.names}
        elif isinstance(d, ast.ImportFrom) and d.module and not d.level:
            out.add(d.module.split(".")[0])
    return out


i = json.loads(sys.stdin.buffer.read())
dosyalar = [Path(f) for f in i["dosyalar"]]
yerel = {f.stem for f in dosyalar} | {p.name for f in dosyalar for p in f.parents if len(p.parts) > len(Path(i["kok"]).parts)}
mod = sorted(set().union(*map(importlar, dosyalar)) - yerel - set(sys.stdlib_module_names) - {"evren_sdk", "google"}) if dosyalar else []
gerek = []
for f in i["gerek"]:
    for s in Path(f).read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if m := re.match(r"\s*([A-Za-z0-9][\w.-]*)", s):
            gerek.append(m[1])
r = subprocess.run([i["python"] or sys.executable, "-I", "-c", DENE], input=json.dumps({"m": mod, "p": gerek}), capture_output=True, text=True, encoding="utf-8", timeout=40)
m_eksik, p_eksik = json.loads(r.stdout) if r.returncode == 0 else (mod, gerek)
ad = lambda x: PAKET.get(x, x)
tek = lambda l: list({re.sub(r"[-_.]+", "-", x).lower(): x for x in l}.values())
print(json.dumps({"hepsi": tek([*map(ad, mod), *gerek]), "eksik": tek([*map(ad, m_eksik), *p_eksik])}, ensure_ascii=False))
