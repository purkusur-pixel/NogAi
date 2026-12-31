"""EVREN RAG motoru. stdin'den tek JSON istek alır, stdout'a tek JSON yanıt yazar.

İki motor vardır ve kullanıcı ayarlardan seçer:
  * basit       : ek kurulum istemez; metni parçalar ve BM25 ile arar.
  * raganything : HKUDS RAG-Anything (LightRAG + MinerU). PDF içindeki tablo, görsel ve
                  formülleri de işler. Ayrı bir sanal ortama kurulur, gömme modeli ister.

Her belge iki motor için de düz metin olarak saklanır; motor değişince basit arama hemen çalışır.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

METIN = {".txt", ".md", ".csv", ".tsv", ".json", ".py", ".js", ".ts", ".java", ".c", ".cpp", ".cs", ".html", ".htm",
         ".xml", ".sql", ".yaml", ".yml", ".log", ".tex", ".ini", ".toml"}
BELGE = {".pdf", ".docx", ".pptx", ".xlsx", ".xlsm"}
YALNIZ_ANYTHING = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp", ".gif", ".doc", ".ppt", ".xls"}
KUCUK = str.maketrans({"I": "ı", "İ": "i"})


def ad_duzelt(ad: str) -> str:
    s = re.sub(r"[^\w-]+", "_", (ad or "genel").strip().translate(KUCUK).lower()).strip("_")
    return s[:60] or "genel"


def _kelimeler(m: str) -> list[str]:
    # Türkçe ekler sonda olduğu için ilk 6 harf kaba bir kök görevi görür.
    return [k[:6] for k in re.findall(r"\w{2,}", m.translate(KUCUK).lower())]


def metin_cikar(p: Path) -> str:
    u = p.suffix.lower()
    if u in METIN:
        ham = p.read_bytes()
        for k in ("utf-8-sig", "cp1254"):
            try:
                m = ham.decode(k)
                break
            except UnicodeDecodeError:
                m = ham.decode("latin-1")
        if u in (".html", ".htm"):
            m = re.sub(r"(?is)<(script|style).*?</\1>", " ", m)
            m = re.sub(r"<[^>]+>", " ", m)
        return m
    if u == ".pdf":
        from pypdf import PdfReader
        return "\n\n".join(f"[Sayfa {i}]\n{s.extract_text() or ''}" for i, s in enumerate(PdfReader(str(p)).pages, 1))
    if u == ".docx":
        from evren_sdk import docx_metni
        return docx_metni(p)
    if u == ".pptx":
        from pptx import Presentation
        return "\n\n".join(f"[Slayt {i}]\n" + "\n".join(
            x.text_frame.text for x in s.shapes if x.has_text_frame) for i, s in enumerate(Presentation(str(p)).slides, 1))
    if u in (".xlsx", ".xlsm"):
        import openpyxl
        w = openpyxl.load_workbook(p, read_only=True, data_only=True)
        return "\n\n".join(f"[Sayfa {s.title}]\n" + "\n".join(
            " | ".join("" if c is None else str(c) for c in r) for r in s.iter_rows(values_only=True)) for s in w)
    return ""


def parcala(m: str, boy: int = 1100, ortusme: int = 150) -> list[str]:
    m = re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", m)).strip()
    out, i = [], 0
    while i < len(m):
        son = min(len(m), i + boy)
        if son < len(m):
            kes = max(m.rfind("\n\n", i + boy // 2, son), m.rfind(". ", i + boy // 2, son) + 1)
            son = kes if kes > i else son
        if m[i:son].strip():
            out.append(m[i:son].strip())
        if son >= len(m):
            break
        i = max(son - ortusme, i + 1)
    return out


class Depo:
    def __init__(self, kok: str, koleksiyon: str):
        self.ad = ad_duzelt(koleksiyon)
        self.yol = Path(kok) / self.ad
        self.yol.mkdir(parents=True, exist_ok=True)

    @property
    def manifest(self) -> dict:
        try:
            return json.loads((self.yol / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"koleksiyon": self.ad, "dosyalar": []}

    def kaydet(self, dosya: Path, motor: str) -> None:
        m = self.manifest
        m["dosyalar"] = [d for d in m.get("dosyalar", []) if d["yol"] != str(dosya)] + [
            {"ad": dosya.name, "yol": str(dosya), "motor": motor, "zaman": time.strftime("%Y-%m-%d %H:%M")}]
        (self.yol / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")

    def basit_ekle(self, dosya: Path) -> int:
        parcalar = parcala(metin_cikar(dosya))
        if parcalar:
            d = self.yol / "basit"
            d.mkdir(exist_ok=True)
            anahtar = hashlib.sha1(str(dosya).encode()).hexdigest()[:16]
            (d / f"{anahtar}.json").write_text(
                json.dumps({"ad": dosya.name, "parcalar": parcalar}, ensure_ascii=False), encoding="utf-8")
        return len(parcalar)

    def basit_ara(self, soru: str, adet: int = 6) -> str:
        parca = []
        for klasor in ("basit", "fallback"):          # fallback: eski Evren sürümünün biçimi
            for f in sorted((self.yol / klasor).glob("*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                except ValueError:
                    continue
                parca += [(d.get("ad") or d.get("name", "?"), p) for p in d.get("parcalar") or d.get("chunks") or []]
        if not parca:
            return f"'{self.ad}' koleksiyonunda belge yok."
        torbalar = [Counter(_kelimeler(p)) for _, p in parca]
        ort = sum(sum(t.values()) for t in torbalar) / len(torbalar) or 1
        puan = [0.0] * len(parca)
        for k in set(_kelimeler(soru)):
            gecen = sum(1 for t in torbalar if k in t)
            if gecen:
                idf = math.log(1 + (len(parca) - gecen + 0.5) / (gecen + 0.5))
                for i, t in enumerate(torbalar):
                    f = t.get(k, 0)
                    if f:
                        puan[i] += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * sum(t.values()) / ort))
        sira = [i for i in sorted(range(len(parca)), key=lambda i: -puan[i]) if puan[i] > 0][:adet]
        if not sira:
            return f"'{self.ad}' içinde bu soruyla eşleşen bölüm bulunamadı."
        return "\n\n".join(f"[Kaynak: {parca[i][0]}]\n{parca[i][1]}" for i in sira)


# ------------------------------------------------------------------ model köprüleri
def _post(base: str, key: str, yol: str, govde: dict, sure: int = 300) -> dict:
    b = {"Content-Type": "application/json"}
    if key:
        b["Authorization"] = "Bearer " + key
    for deneme in range(4):
        try:
            r = urllib.request.Request(base.rstrip("/") + yol, data=json.dumps(govde).encode(), headers=b, method="POST")
            with urllib.request.urlopen(r, timeout=sure) as y:
                return json.loads(y.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and deneme < 3:
                time.sleep(2 ** deneme * 2)
                continue
            raise RuntimeError(f"{yol} {e.code}: {e.read()[:300].decode('utf-8', 'replace')}") from None
    raise RuntimeError("Model yanıt vermedi.")


def gomme(cfg: dict, metinler: list[str]) -> list[list[float]]:
    v = _post(cfg["base_url"], cfg.get("api_key", ""), "/embeddings", {"model": cfg["model"], "input": metinler})
    return [d["embedding"] for d in sorted(v["data"], key=lambda d: d.get("index", 0))]


class _Sozluk:
    """LightRAG'in parça boyutu hesabı için çevrimdışı belirteçleyici (3 harf = 1 belirteç).

    Varsayılan tiktoken ilk kullanımda sözlük indirir; kapalı ağlarda bu adım hata veriyordu.
    """

    def __init__(self):
        self.no, self.parca = {}, []

    def encode(self, m: str, **_) -> list[int]:
        out = []
        for i in range(0, len(m), 3):
            p = m[i:i + 3]
            if p not in self.no:
                self.no[p] = len(self.parca)
                self.parca.append(p)
            out.append(self.no[p])
        return out

    def decode(self, t: list[int], **_) -> str:
        return "".join(self.parca[i] for i in t)


def _anything(depo: Depo, istek: dict):
    import logging

    # RAG-Anything 'mineru' komutunu PATH'te arar; komut sanal ortamın içindedir.
    os.environ["PATH"] = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")

    import numpy as np
    from lightrag.utils import EmbeddingFunc, Tokenizer
    from raganything import RAGAnything, RAGAnythingConfig

    logging.getLogger("lightrag").setLevel(logging.WARNING)
    m, g = istek["llm"], istek["gomme"]
    if not g.get("model"):
        raise RuntimeError("RAG-Anything için ayarlardan bir gömme (embedding) modeli seçin.")

    async def llm(prompt, system_prompt=None, history_messages=None, image_data=None, messages=None, **_):
        if not messages:
            ic = prompt if not image_data else [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}]
            messages = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + list(
                history_messages or []) + [{"role": "user", "content": ic}]
        messages = [x for x in messages if x]
        v = await asyncio.to_thread(_post, m["base_url"], m.get("api_key", ""), "/chat/completions",
                                    {"model": m["model"], "messages": messages, "temperature": 0.1})
        return v["choices"][0]["message"].get("content") or ""

    async def gom(metinler):
        return np.array(await asyncio.to_thread(gomme, g, list(metinler)), dtype="float32")

    # Farklı gömme modellerinin vektörleri karışmasın diye model başına ayrı klasör.
    iz = hashlib.sha1(f"{g['model']}:{g['boyut']}".encode()).hexdigest()[:8]
    kok = depo.yol / f"anything-{iz}"
    gorsel = bool(m.get("gorsel"))
    cfg = RAGAnythingConfig(working_dir=str(kok), parser=istek.get("ayristirici") or "mineru", parse_method="auto",
                            enable_image_processing=gorsel, display_content_stats=False)
    return RAGAnything(config=cfg, llm_model_func=llm, vision_model_func=llm if gorsel else None,
                       lightrag_kwargs={"tokenizer": Tokenizer("evren", _Sozluk())},
                       embedding_func=EmbeddingFunc(embedding_dim=int(g["boyut"]), max_token_size=8192, func=gom)), kok


async def _anything_ekle(depo: Depo, dosya: Path, istek: dict) -> str:
    rag, kok = _anything(depo, istek)

    async def metinle():
        rag._parser_installation_checked = True
        await rag.insert_content_list([{"type": "text", "text": metin_cikar(dosya), "page_idx": 0}],
                                      file_path=str(dosya))
    try:
        if dosya.suffix.lower() in METIN:
            await metinle()         # düz metinde MinerU modellerine gerek yok
            return ""
        try:
            await rag.process_document_complete(file_path=str(dosya), output_dir=str(kok / "ayristirma"),
                                                **({"backend": "pipeline"} if rag.config.parser == "mineru" else {}))
            return ""
        except Exception as e:  # noqa: BLE001
            if not metin_cikar(dosya).strip():
                raise
            await metinle()
            return (" Uyarı: belge ayrıştırıcı çalışmadı, bu yüzden yalnızca metin işlendi; tablo ve görseller "
                    f"atlandı. Neden: {str(e)[:300]}")
    finally:
        await rag.finalize_storages()


async def _anything_sor(depo: Depo, soru: str, kip: str, istek: dict) -> str:
    rag, kok = _anything(depo, istek)
    if not any(kok.glob("vdb_chunks.json")):
        return ""
    rag._parser_installation_checked = True
    try:
        b = await rag._ensure_lightrag_initialized()
        if not (b or {}).get("success"):
            raise RuntimeError((b or {}).get("error", "RAG-Anything başlatılamadı"))
        return await rag.aquery(soru, mode=kip, enable_rerank=False) or ""
    finally:
        await rag.finalize_storages()


def calistir(i: dict) -> dict:
    e = i["eylem"]
    if e == "gomme_test":
        v = gomme(i["gomme"], ["Merhaba Evren"])
        return {"boyut": len(v[0])}
    if e == "liste":
        kok = Path(i["kok"])
        out = []
        for d in sorted(kok.iterdir()) if kok.is_dir() else []:
            if d.is_dir():
                m = Depo(i["kok"], d.name).manifest
                out.append({"ad": d.name, "dosyalar": m.get("dosyalar") or [
                    {"ad": f.get("name", "?"), "yol": f.get("path", ""), "motor": "basit"} for f in m.get("files", [])]})
        return {"koleksiyonlar": out}
    depo = Depo(i["kok"], i["koleksiyon"])
    if e == "sil":
        shutil.rmtree(depo.yol)
        return {"sonuc": f"'{depo.ad}' silindi."}
    if e == "ekle":
        dosya = Path(i["dosya"]).resolve()
        u = dosya.suffix.lower()
        if not dosya.is_file():
            raise FileNotFoundError(f"Dosya bulunamadı: {dosya}")
        if u not in METIN | BELGE | YALNIZ_ANYTHING:
            raise ValueError(f"{u} dosyaları desteklenmiyor.")
        n = depo.basit_ekle(dosya)
        uyari = ""
        if i["motor"] == "raganything":
            uyari = asyncio.run(_anything_ekle(depo, dosya, i))
        elif not n:
            raise ValueError(f"{dosya.name} içinde metin bulunamadı. Taranmış belge ve görseller için "
                             "ayarlardan RAG-Anything motorunu seçin.")
        depo.kaydet(dosya, i["motor"])
        return {"sonuc": f"'{dosya.name}' {depo.ad} koleksiyonuna eklendi ({n} bölüm, motor: {i['motor']}).{uyari}"}
    if e == "sorgu":
        if i["motor"] == "raganything":
            y = asyncio.run(_anything_sor(depo, i["soru"], i.get("kip") or "mix", i))
            if y:
                return {"sonuc": y, "motor": "raganything"}
            return {"sonuc": "(Bu koleksiyon RAG-Anything ile işlenmemiş, basit arama kullanıldı.)\n\n"
                             + depo.basit_ara(i["soru"]), "motor": "basit"}
        return {"sonuc": depo.basit_ara(i["soru"]), "motor": "basit"}
    raise ValueError("Bilinmeyen eylem")


def main() -> None:
    istek = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    asil, sys.stdout = sys.stdout, sys.stderr       # kütüphane çıktıları yanıta karışmasın
    try:
        y = {"ok": True, **calistir(istek)}
    except Exception as e:  # noqa: BLE001
        y = {"ok": False, "hata": f"{e}" or type(e).__name__}
    asil.write(json.dumps(y, ensure_ascii=False))
    asil.flush()


if __name__ == "__main__":
    main()
