"""Uzun raporda birçok başlığı tek çağrıda doldurur, her birini ayrı kaydeder, sonunda sayfayı yenileyip denetler."""
from __future__ import annotations

import html
import re
import time

from evren_sdk import calisma_klasoru, yz_reddet

from tarayici import BAG, ILETI, _alan_listesi, _baglan, _bekle, _bul, _denetle, _doldur, _sekme, _sorular

METINLER = {"metin düzenleyici", "textarea", "text", "url", "search", "number", "date", "email", "tel"}


def _sade(t: str) -> str:
    return " ".join(re.findall(r"\w+", t.translate(str.maketrans("İI", "iı")).lower()))


def _bolum_alanlari(s, baslik: str) -> list[dict]:
    """Başlığa ait alanlar. Kapalı bölümse başlığa bir kez tıklayıp açar."""
    q = _sade(baslik)
    for tur in range(2):
        l = _alan_listesi(s)
        for uyar in (lambda b: b == q, lambda b: b.startswith(q) or (b and q.startswith(b)), lambda b: q in b):
            if u := {x["baslik"] for x in l if uyar(_sade(x["baslik"]))}:
                if len(u) > 1:
                    raise ValueError("başlık birden çok yere uyuyor: " + "; ".join(sorted(u)[:4]) + ". Tam adını yaz.")
                return [x for x in l if x["baslik"] in u]
        if tur == 0:
            o = s.get_by_text(baslik, exact=False).first
            if not o.count():
                break
            try:
                o.click(timeout=3_000)
                s.wait_for_timeout(500)
            except Exception:  # noqa: BLE001 - tıklanabilir başlık değil
                break
    raise ValueError("bu başlığın altında doldurulacak alan bulunamadı; alanlar eylemindeki # satırını aynen yaz veya secici ver")


def _sec_alan(l: list[dict], ad: str) -> dict:
    """Alan adı etikete veya türe uyar: 'Kanıt', 'metin düzenleyici', 'select'. 'textarea 2' ikincisidir."""
    m = re.fullmatch(r"(.+?)\s+(\d+)", ad.strip())
    for q, n in [(_sade(ad), 1)] + ([(_sade(m[1]), int(m[2]))] if m else []):
        for u in ([x for x in l if _sade(x["etiket"]) == q], [x for x in l if x["tur"] == q or _sade(x["tur"]) == q], [x for x in l if q in _sade(x["etiket"])]):
            if len(u) >= n:
                return u[n - 1]
    raise ValueError(f"'{ad}' alanı yok. Bu başlıktaki alanlar: " + ", ".join(f"{x['etiket']} ({x['tur']})" for x in l)[:400])


def _duz(t: str) -> str:
    return _sade(BAG.sub(r"\1", t))


def _oku(s, sec: str) -> str:
    o = _bul(s, sec)
    return o.inner_text() if o.evaluate("e => e.isContentEditable") else o.input_value()


def _yaz(s, x: dict, deger: str, uzerine: bool) -> None:
    sec = x["secici"]
    if x["tur"] in ("checkbox", "radio"):
        _bul(s, sec).set_checked(deger.strip().lower() not in ("", "hayır", "hayir", "false", "0", "boş"))
    elif x["tur"] == "select":
        o = _bul(s, sec)
        ad = o.evaluate("(e, d) => { const f = (t) => t.toLocaleLowerCase('tr').replace(/\\s+/g, ' ').trim(), q = f(d), l = [...e.options]; const o = l.find((x) => f(x.text) === q || f(x.value) === q) || l.find((x) => f(x.text).startsWith(q)) || l.find((x) => f(x.text).includes(q)); return o ? o.index : -1; }", deger)
        if ad < 0:
            raise ValueError(f"'{deger}' seçeneği yok: {x['deger'][:300]}")
        o.select_option(index=ad)
    else:
        eski = _oku(s, sec).strip()
        if eski and not uzerine and _duz(eski) != _duz(deger):
            raise ValueError(f"alan dolu, dokunulmadı: \"{eski[:200]}\". Üzerine yazmak kullanıcının isteğine uyuyorsa uzerine_yaz: true ver")
        r = _doldur(s, sec, deger)
        if "UYARI" in r:
            raise ValueError(r)


def _kaydet(s, l: list[dict], ad: str, sec: str, site: str) -> str:
    """Bu başlığın kaydet düğmesine basar, sayfanın iletisini döndürür."""
    if not sec:
        d = [x for x in l if x["tur"] in ("button", "submit") and _sade(ad) in _sade(x["etiket"])]
        if len(d) != 1:
            raise ValueError(f"bu başlıkta {len(d)} '{ad}' düğmesi var; kaydet_secici ver. Düğmeler: " + ", ".join(x["etiket"] for x in l if x["tur"] in ("button", "submit"))[:200])
        sec = d[0]["secici"]
    _denetle(s, "tikla", sec, False, site)
    eski = s.evaluate(ILETI)
    _bul(s, sec).click()
    s.wait_for_timeout(300)
    s.wait_for_load_state("domcontentloaded")
    try:
        s.wait_for_load_state("networkidle", timeout=2_500)
    except Exception:  # noqa: BLE001 - sürekli istek yapan sayfa
        pass
    return "; ".join(x for x in dict.fromkeys(s.evaluate(ILETI)) if x not in eski)[:200]


def _ilerleme(ad: str, not_: str) -> None:
    f = calisma_klasoru() / "rapor-ilerleme.md"
    yeni = not f.exists()
    with f.open("a", encoding="utf-8") as y:
        y.write(("# Rapor ilerlemesi\n\n" if yeni else "") + f"- {ad}: {not_} ({time.strftime('%d.%m %H:%M')})\n")


def rapor_doldur(bolumler: list[dict], url: str = "", kaydet: str = "Kaydet", uzerine_yaz: bool = False, beklenen_site: str = "") -> str:
    """Verilen başlıkları sırayla doldurup ayrı ayrı kaydeder. Birinde sorun çıkarsa ötekiler sürer."""
    from playwright.sync_api import sync_playwright

    if not bolumler:
        raise ValueError("bolumler boş.")
    url = html.unescape(str(url or "").strip())
    yz_reddet(url)
    durum: list[list] = []                            # [ad, sonuç, sayfa, [(alan, değer)]]
    with sync_playwright() as pw:
        t = _baglan(pw)
        if not t:
            raise ValueError("Açık NogAi penceresi yok. Önce tarayici_kullan ile rapor sayfasını aç, girişi kullanıcı yapsın.")
        s = _sekme(t, url)
        s.set_default_timeout(15_000)
        s.bring_to_front()
        sorular, onayla = _sorular(s)

        def git(a: str):
            if a and s.url.split("#")[0] != a.split("#")[0]:
                s.goto(a, wait_until="domcontentloaded", timeout=30_000)
                s.wait_for_timeout(500)
            _denetle(s, "doldur", "", True, beklenen_site)
        for b in bolumler:
            ad = str(b.get("baslik") or "").strip()
            try:
                git(html.unescape(str(b.get("url") or url)))
                sayfa = s.url
                yazilan = []
                l = _bolum_alanlari(s, ad) if not all(a.get("secici") for a in b.get("alanlar") or [{}]) or not b.get("kaydet_secici") else []
                for a in b.get("alanlar") or []:
                    if a.get("secici"):
                        _bekle(s, _bul(s, a["secici"]), a["secici"])
                        x = next((x for x in _alan_listesi(s) if x["secici"] == a["secici"]), None) or {"secici": a["secici"], "tur": _bul(s, a["secici"]).evaluate("e => e.isContentEditable ? 'metin düzenleyici' : e.tagName === 'INPUT' ? e.type : e.tagName.toLowerCase()"), "deger": ""}
                    else:
                        x = _sec_alan(l, str(a.get("alan") or "metin düzenleyici"))
                    _yaz(s, x, str(a.get("deger") or ""), uzerine_yaz)
                    if x["tur"] in METINLER:
                        yazilan.append((x["secici"], str(a["deger"])))
                onayla[0] = "kaydet"                  # "Kaydedilsin mi?" sorusu; gönderme ve silme düğmesine basılmaz
                n = len(sorular)
                try:
                    ileti = _kaydet(s, l, kaydet, str(b.get("kaydet_secici") or ""), beklenen_site)
                finally:
                    onayla[0] = False
                if ret := [x.split(" (vazgeçildi")[0] for x in sorular[n:] if "(vazgeçildi" in x]:
                    raise ValueError("; ".join(ret) + " Bu soru kaydetmekten fazlasını istediği için kabul edilmedi, başlık kaydedilmedi. Kullanıcıya bildir.")
                durum.append([ad, "kaydedildi" + (f"; sayfa: {ileti}" if ileti else ""), sayfa, yazilan])
            except Exception as e:  # noqa: BLE001 - tek başlık ötekileri durdurmaz
                durum.append([ad, "YAPILAMADI: " + " ".join(str(e).split())[:500], "", []])
        # Asıl denetim: sayfa yeniden yüklenince yazılanlar duruyor mu?
        for sayfa in dict.fromkeys(d[2] for d in durum if d[2]):
            onayla[0] = True
            try:
                s.goto(sayfa, wait_until="domcontentloaded", timeout=30_000)
                s.wait_for_timeout(800)
                tum = _duz(s.evaluate("() => [...document.querySelectorAll('input:not([type=password]), textarea')].map((e) => e.value.replace(/<[^>]+>/g, ' ')).join(' ') + ' ' + document.body.textContent") + " " + " ".join(c.evaluate("() => document.body ? document.body.innerText : ''") for c in s.frames[1:]))
                for d in durum:
                    if d[2] == sayfa:
                        eksik = [sec for sec, y in d[3] if _duz(y)[:120] not in tum]
                        d[1] += "; sayfa yenilenince yazı GÖRÜNMÜYOR, denetle" if eksik else "; sayfa yenilenip denetlendi" if d[3] else ""
            except Exception as e:  # noqa: BLE001
                for d in durum:
                    if d[2] == sayfa:
                        d[1] += f"; denetlenemedi: {str(e).splitlines()[0][:100]}"
    for d in durum:
        if d[2] and "GÖRÜNMÜYOR" not in d[1]:
            _ilerleme(d[0], d[1])
    iyi = sum(1 for d in durum if d[2] and "GÖRÜNMÜYOR" not in d[1])
    return f"{iyi}/{len(durum)} başlık kaydedildi. İlerleme rapor-ilerleme.md dosyasına yazıldı.\n" + "\n".join(f"- {d[0]}: {d[1]}" for d in durum)
