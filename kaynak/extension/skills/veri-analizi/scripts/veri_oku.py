"""Tablo okuma: CSV, Excel, SPSS, Stata, SAS, SQLite, Word tablosu."""
from __future__ import annotations

import csv
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from evren_sdk import girdi_yolu

METIN = {".csv", ".tsv", ".txt", ".dat"}


def _metin(f: Path) -> pd.DataFrame:
    ham = f.read_bytes()
    for k in ("utf-8-sig", "cp1254"):
        try:
            t = ham.decode(k)
            break
        except UnicodeDecodeError:
            continue
    else:
        t = ham.decode("latin-1")
    ilk = "\n".join(t.splitlines()[:30])
    try:
        ayrac = csv.Sniffer().sniff(ilk, delimiters=";,\t|").delimiter
    except csv.Error:
        ayrac = max(";,\t|", key=ilk.count)
    import io
    d = pd.read_csv(io.StringIO(t), sep=ayrac, skipinitialspace=True)
    # Baştaki sıfırı anlamlı kodlar (öğrenci no, posta kodu) sayıya çevrilince bozulur; metin kalsın.
    if re.search(r'(^|[;,\t|])\s*"?0\d', t, re.M):
        ham_d = pd.read_csv(io.StringIO(t), sep=ayrac, skipinitialspace=True, dtype=str)
        for s in d.columns:
            if pd.api.types.is_numeric_dtype(d[s]) and ham_d[s].dropna().str.fullmatch(r"\d+").all() and ham_d[s].dropna().str.match(r"0\d").any():
                d[s] = ham_d[s]
    # Türkçe ondalık virgül: "12,5" ve "1.234,5"
    for s in d.columns:
        if pd.api.types.is_numeric_dtype(d[s]) or pd.api.types.is_bool_dtype(d[s]):
            continue
        dolu = d[s].dropna().astype(str).str.strip()
        if len(dolu) and dolu.str.fullmatch(r"-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?").all() and dolu.str.contains(",").any():
            d[s] = pd.to_numeric(d[s].astype(str).str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce")
    return d


def doc_docx(f: Path) -> Path:
    """Eski .doc dosyasını bilgisayardaki Word ile .docx yapar."""
    hedef = Path(tempfile.mkdtemp(prefix="evren-doc-")) / (f.stem + ".docx")
    if sys.platform != "win32":
        raise ValueError("Eski .doc biçimi doğrudan okunamıyor. Dosyayı Word'de .docx olarak kaydedin.")
    ps = "param($a,$b); $w=New-Object -ComObject Word.Application; $w.Visible=$false; $w.DisplayAlerts=0; $w.AutomationSecurity=3; try { $d=$w.Documents.Open($a,$false,$true); $d.SaveAs2($b,16); $d.Close($false) } finally { $w.Quit() }"
    betik = hedef.with_suffix(".ps1")
    betik.write_text(ps, encoding="utf-8-sig")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(betik), str(f), str(hedef)], capture_output=True, timeout=120)
    if not hedef.exists():
        raise ValueError("Eski .doc dosyası çevrilemedi. Bu iş bilgisayarda Microsoft Word ister; dosyayı Word'de .docx olarak kaydedip yeniden deneyin.")
    return hedef


def _word(f: Path) -> dict[str, pd.DataFrame]:
    import docx
    out = {}
    for i, t in enumerate(docx.Document(str(f)).tables, 1):
        s = [[h.text.strip() for h in r.cells] for r in t.rows]
        if len(s) < 2:
            continue
        bas = [b or f"Sütun{j}" for j, b in enumerate(s[0], 1)]
        bas = [b if bas[:j].count(b) == 0 else f"{b}_{bas[:j].count(b) + 1}" for j, b in enumerate(bas)]
        d = pd.DataFrame(s[1:], columns=bas).replace(["", "-", "–", ".", "NA", "N/A", "nan", "NaN"], None)
        for k in d.columns:
            v = d[k].dropna().str.replace(",", ".", regex=False)
            if len(v) and v.str.fullmatch(r"-?\d+(\.\d+)?").all():
                d[k] = pd.to_numeric(d[k].str.replace(",", ".", regex=False))
        out[f"Tablo {i}"] = d
    if not out:
        raise ValueError("Word belgesinde veri tablosu yok.")
    return out


def _sqlite(f: Path, tablo: str):
    b = sqlite3.connect(f"file:{f.as_posix()}?mode=ro", uri=True)
    try:
        adlar = [r[0] for r in b.execute("select name from sqlite_master where type in ('table','view') and name not like 'sqlite_%' order by name")]
        if not adlar:
            raise ValueError("Veritabanında tablo yok.")
        if re.match(r"\s*(select|with)\b", tablo, re.I):
            return pd.read_sql_query(tablo, b), adlar
        ad = tablo or adlar[0]
        if ad not in adlar:
            raise ValueError(f"'{ad}' tablosu yok. Tablolar: {', '.join(adlar)}")
        return pd.read_sql_query('select * from "' + ad.replace('"', '""') + '"', b), adlar
    finally:
        b.close()


def _excel(f: Path) -> dict[str, pd.DataFrame]:
    """Bütün sayfalar. Üstünde başlık yazısı olan sayfalarda gerçek başlık satırını bulur."""
    out = {}
    with pd.ExcelFile(f) as x:
        for ad in x.sheet_names:
            d = x.parse(ad)
            if len(d.columns) > 1 and sum(str(c).startswith("Unnamed:") for c in d.columns) * 2 >= len(d.columns):
                h = x.parse(ad, header=None, nrows=20)
                en = h.notna().sum(axis=1).max()
                for i, r in enumerate(h.itertuples(index=False)):
                    v = [c for c in r if pd.notna(c)]
                    if len(v) > 1 and len(v) >= 0.7 * en and all(isinstance(c, str) for c in v) and len(set(v)) == len(v):
                        d = x.parse(ad, header=i)
                        break
            d = d.dropna(how="all")
            out[ad] = d.drop(columns=[c for c in d.columns if str(c).startswith("Unnamed:") and d[c].isna().all()]).reset_index(drop=True)
    return out


def hepsi(dosya: str) -> dict[str, pd.DataFrame]:
    """Dosyadaki bütün tablolar {tablo adı: veri}; tek tablolu biçimlerde ad boştur."""
    f = girdi_yolu(dosya)
    u = f.suffix.lower()
    if u in (".xlsx", ".xlsm", ".xls"):
        return _excel(f)
    if u in (".docx", ".doc"):
        return _word(doc_docx(f) if u == ".doc" else f)
    d, b = oku(dosya)
    return {"": hazirla(dosya)[0] if len(d) and b["degerler"] else d}


def oku(dosya: str, tablo: str = "") -> tuple[pd.DataFrame, dict]:
    """(veri, bilgi) döndürür. bilgi: tablolar, secilen, etiketler {sütun: açıklama}, degerler {sütun: {kod: etiket}}."""
    f, tablo = girdi_yolu(dosya), str(tablo or "")
    if not f.exists():
        raise FileNotFoundError(f"Dosya bulunamadı: {dosya}")
    u, b = f.suffix.lower(), {"tablolar": [], "secilen": tablo, "etiketler": {}, "degerler": {}}

    def sec(l: dict):
        ad = tablo or next(iter(l))
        if ad not in l:
            raise ValueError(f"'{ad}' yok. Seçenekler: {', '.join(l)}")
        b.update(tablolar=list(l), secilen=ad)
        return l[ad]
    if u in METIN:
        d = _metin(f)
    elif u in (".xlsx", ".xlsm", ".xls"):
        d = sec(_excel(f))
    elif u in (".sav", ".zsav", ".por", ".dta", ".sas7bdat"):
        import pyreadstat
        fn = {".sav": pyreadstat.read_sav, ".zsav": pyreadstat.read_sav, ".por": pyreadstat.read_por, ".dta": pyreadstat.read_dta, ".sas7bdat": pyreadstat.read_sas7bdat}[u]
        d, m = fn(str(f))
        b["etiketler"] = {k: v for k, v in (m.column_names_to_labels or {}).items() if v}
        b["degerler"] = dict(m.variable_value_labels or {})
    elif u in (".db", ".sqlite", ".sqlite3", ".db3"):
        d, b["tablolar"] = _sqlite(f, tablo)
        b["secilen"] = tablo or b["tablolar"][0]
    elif u in (".docx", ".doc"):
        d = sec(_word(doc_docx(f) if u == ".doc" else f))
    elif u == ".json":
        d = pd.json_normalize(pd.read_json(f, typ="series").tolist()) if f.read_text(encoding="utf-8-sig").lstrip()[:1] == "[" else pd.read_json(f)
    else:
        raise ValueError(f"'{u}' uzantısı desteklenmiyor. Desteklenenler: csv, tsv, xlsx, xls, sav, por, dta, sas7bdat, sqlite, db, docx, doc, json.")
    d.columns = [str(c).strip() for c in d.columns]
    if d.columns.duplicated().any():
        raise ValueError("Aynı adda sütunlar var: " + ", ".join(d.columns[d.columns.duplicated()]))
    return d, b


ISLEM = {"=": lambda s, v: s == v, "!=": lambda s, v: s != v, ">": lambda s, v: s > v, ">=": lambda s, v: s >= v, "<": lambda s, v: s < v, "<=": lambda s, v: s <= v}


def hazirla(dosya: str, tablo: str = "", filtre: list | None = None, etiketle: bool = True) -> tuple[pd.DataFrame, dict]:
    """Okur, satır süzer ve SPSS değer etiketlerini uygular."""
    d, b = oku(dosya, tablo)
    for f in filtre or []:
        s, i, v = sutun(d, f["sutun"]), f.get("islem", "="), f.get("deger")
        if i == "dolu":
            d = d[d[s].notna()]
            continue
        if i not in ISLEM:
            raise ValueError(f"Bilinmeyen süzgeç işlemi: {i}")
        if pd.api.types.is_numeric_dtype(d[s]):
            v = float(str(v).replace(",", "."))
            d = d[ISLEM[i](d[s], v)]
        else:
            d = d[ISLEM[i](d[s].astype(str), str(v))]
    if etiketle:
        for s, m in b["degerler"].items():
            # Yalnızca bütün değerleri etiketli olan sütun kategoriye çevrilir; ölçek maddeleri sayı kalır.
            v = d[s].dropna().unique() if s in d else []
            if len(v) and len(m) <= 12 and all(x in m for x in v) and not _olcek(m):
                d[s] = d[s].map(m)
    if not len(d):
        raise ValueError("Süzgeçten sonra satır kalmadı.")
    return d, b


def _olcek(m: dict) -> bool:
    return bool(re.search(r"kat[ıi]l[ıi]|agree|her zaman|hiçbir zaman|always|never|memnun|satisf", " ".join(map(str, m.values())), re.I))


def sutun(d: pd.DataFrame, ad: str) -> str:
    if ad in d.columns:
        return ad
    k = [c for c in d.columns if c.casefold() == str(ad).casefold()]
    if len(k) == 1:
        return k[0]
    raise ValueError(f"'{ad}' sütunu yok. Sütunlar: {', '.join(d.columns[:60])}")


def sayisal(d: pd.DataFrame, ad: str) -> pd.Series:
    s = d[sutun(d, ad)]
    if pd.api.types.is_bool_dtype(s):
        return s.astype(int)
    if not pd.api.types.is_numeric_dtype(s):
        y = pd.to_numeric(s, errors="coerce")
        if y.notna().sum() < s.notna().sum():
            raise ValueError(f"'{ad}' sayısal değil; örnek değer: {s.dropna().iloc[0]!r}")
        s = y
    return s


def md(basliklar: list, satirlar: list) -> str:
    h = lambda x: "" if x is None else str(x).replace("|", "/").replace("\n", " ")
    return "\n".join("| " + " | ".join(map(h, r)) + " |" for r in [basliklar, ["---"] * len(basliklar), *satirlar])
