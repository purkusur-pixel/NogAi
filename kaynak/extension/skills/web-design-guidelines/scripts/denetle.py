"""Arayüz dosyalarında kurala uymayan yerleri model kullanmadan bulur. Yalnızca okur."""
from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

from evren_sdk import calisma_klasoru, girdi_yolu

ATLA = {".git", "node_modules", "venv", ".venv", "dist", "build", "__pycache__", "bin", "obj", ".next", "ciktilar"}
SABLON = {".html", ".htm", ".cshtml", ".razor", ".ejs", ".jinja", ".j2"}
KOD = {".jsx", ".tsx", ".vue", ".svelte"}
BICIM = {".css", ".scss", ".less"}
# (desen, açıklama): her satırda ayrı aranır
SATIR = [
    (r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b", "yakınlaştırma engellenmiş"),
    (r"transition(-property)?\s*:\s*all\b|\btransition-all\b", "transition: all yerine değişen özellikleri tek tek yazın"),
    (r"<(div|span|li|td)\b[^>]*\bon[cC]lick\s*=", "tıklanan öğe button veya a olmalı"),
    (r"on[pP]aste\s*=[^>]*(preventDefault|return false)", "yapıştırma engellenmiş"),
    (r"\b(toLocaleDateString|toLocaleTimeString|toLocaleString)\(\s*\)", "dil belirtilmemiş: 'tr-TR' verin"),
    (r"<a\b[^>]*href\s*=\s*[\"'](#|javascript:[^\"']*)[\"']", "bağlantı bir yere gitmiyor; işlemse button kullanın"),
]


class _Html(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bulgu, self.etiket_for, self.alan, self.dugme, self.label, self.basliklar = [], set(), [], None, 0, []

    def yaz(self, m, satir=None):
        self.bulgu.append((satir or self.getpos()[0], m))

    def handle_starttag(self, ad, ozellik):
        a = {k: (v or "") for k, v in ozellik}
        isimli = any(a.get(k) for k in ("aria-label", "aria-labelledby", "title"))
        if ad == "html" and not a.get("lang"):
            self.yaz("html etiketinde lang yok (Türkçe için lang=\"tr\")")
        elif ad == "img":
            if "alt" not in a:
                self.yaz("görselde alt yok; süs ise alt=\"\"")
            if not (a.get("width") and a.get("height")) and "aspect-ratio" not in a.get("style", ""):
                self.yaz("görselde width ve height yok, yüklenirken sayfa kayar")
            if self.dugme and a.get("alt"):
                self.dugme[1] = True
        elif ad == "label":
            self.label += 1
            if a.get("for"):
                self.etiket_for.add(a["for"])
        elif ad in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button", "reset", "image"):
            self.alan.append((self.getpos()[0], a.get("id", ""), isimli or self.label > 0))
            if not a.get("name") and not a.get("id"):
                self.yaz("form alanında name yok")
        elif ad in ("button", "a"):
            self.dugme = [self.getpos()[0], isimli]
        elif re.fullmatch(r"h[1-6]", ad):
            n = int(ad[1])
            if self.basliklar and n > self.basliklar[-1] + 1:
                self.yaz(f"başlık düzeyi atlanmış: h{self.basliklar[-1]} sonrası h{n}")
            self.basliklar.append(n)
        if "autofocus" in a:
            self.yaz("autofocus telefonda klavyeyi açar; gerekli mi")
        if re.fullmatch(r"0*[1-9]\d*", a.get("tabindex", "")):
            self.yaz("tabindex 0'dan büyük, klavye sırasını bozar")

    def handle_data(self, d):
        if self.dugme and d.strip():
            self.dugme[1] = True

    def handle_endtag(self, ad):
        if ad == "label":
            self.label = max(0, self.label - 1)
        elif ad in ("button", "a") and self.dugme:
            if not self.dugme[1]:
                self.yaz("yalnızca simge içeren düğme veya bağlantıda aria-label yok", self.dugme[0])
            self.dugme = None

    def bitir(self):
        for satir, kimlik, var in self.alan:
            if not var and kimlik not in self.etiket_for:
                self.yaz("form alanının etiketi yok (label veya aria-label)", satir)


def _css(metin: str) -> list:
    b = []
    for m in re.finditer(r"([^{}]*)\{([^{}]*)\}", metin):
        sec, govde = m[1].strip(), m[2]
        satir = metin.count("\n", 0, m.start(2)) + 1
        if re.search(r"outline\s*:\s*(none|0)\b", govde) and not re.search(r"box-shadow|border|background", govde):
            b.append((satir, "outline kaldırılmış, yerine görünür odak biçimi konmamış"))
    if re.search(r"@keyframes|animation\s*:", metin) and "prefers-reduced-motion" not in metin:
        b.append((1, "animasyon var, prefers-reduced-motion durumu yok"))
    return b


def arayuz_denetle(yol: str = ".") -> str:
    """HTML, CSS ve bileşen dosyalarını tarar; dosya:satır biçiminde bulgu listeler."""
    kok = girdi_yolu(yol)
    uzanti = SABLON | KOD | BICIM
    dosyalar = [kok] if kok.is_file() else sorted(
        p for p in kok.rglob("*") if p.suffix.lower() in uzanti and p.is_file()
        and not ATLA & set(p.relative_to(kok).parts[:-1]) and ".min." not in p.name)
    if not dosyalar:
        return "Denetlenecek arayüz dosyası bulunamadı."
    out, toplam, temiz = [], 0, 0
    for p in dosyalar[:300]:
        if p.stat().st_size > 1_000_000:
            continue
        metin, uz, b = p.read_text(encoding="utf-8-sig", errors="replace"), p.suffix.lower(), []
        if uz in SABLON:
            h = _Html()
            h.feed(metin)
            h.bitir()
            b += h.bulgu
            for m in re.finditer(r"<style[^>]*>(.*?)</style>", metin, re.S | re.I):
                kay = metin.count("\n", 0, m.start(1))
                b += [(s + kay, t) for s, t in _css(m[1])]
        elif uz in BICIM:
            b += _css(metin)
        for i, s in enumerate(metin.splitlines(), 1):
            b += [(i, t) for d, t in SATIR if re.search(d, s)]
        if uz in KOD:
            for m in re.finditer(r"<img\b[^>]*>", metin, re.S):
                if not re.search(r"\balt\s*=", m[0]):
                    b.append((metin.count("\n", 0, m.start()) + 1, "görselde alt yok"))
        b = sorted(set(b))
        toplam += len(b)
        temiz += not b
        if b and len(out) < 200:
            try:
                ad = p.relative_to(calisma_klasoru().resolve()).as_posix()
            except ValueError:
                ad = p.name
            out += [f"{ad}:{s} {t}" for s, t in b]
    if not out:
        return f"{len(dosyalar)} dosya tarandı, bu kurallara takılan yer yok. kurallar.md içindeki göz ve kullanım kuralları ayrıca bakılmalı."
    return f"{len(dosyalar)} dosya, {toplam} bulgu, {temiz} temiz dosya\n" + "\n".join(out[:120]) + (f"\n... {toplam - 120} bulgu daha" if toplam > 120 else "")
