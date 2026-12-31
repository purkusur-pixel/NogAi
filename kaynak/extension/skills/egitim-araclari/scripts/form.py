"""Google Forms anketi veya testi kuran Apps Script kodu ile kurulum sayfasını yazar."""
from __future__ import annotations

import html
import json
from pathlib import Path

from evren_sdk import cikti_yolu
from ortak import dosya_adi, gercek, gomulu, sorulari_al

SABLON = Path(__file__).resolve().parent.parent / "sablon"
# (başlık, açıklama, işaret yazısı, tarayıcı seçicisi). Seçiciler gerçek sayfada denenmedi; model önce 'alanlar' ile denetler.
ADIMLAR = [
    ("script.new adresini açın", "Google hesabınızla giriş yapın. Boş bir Apps Script projesi açılır.", "", ""),
    ("Hazır kodu silin, bu kodu yapıştırın", "Ortadaki kod alanına tıklayın. Ctrl+A, sonra Ctrl+V.", "Kodu buraya yapıştırın", ".monaco-editor"),
    ("Kaydedin", "Üstteki disket simgesi (Projeyi kaydet / Save project) veya Ctrl+S.", "Önce kaydedin", "[aria-label*='kaydet' i], [aria-label*='Save project' i]"),
    ("Çalıştır'a basın", "Üst çubukta işlev olarak formuOlustur seçili olmalı. Yanındaki Çalıştır (Run) düğmesine basın.", "Çalıştır", "[aria-label*='çalıştır' i], [aria-label*='Run the selected' i]"),
    ("İzin verin (ilk seferde)", "Google, kodun formlarınıza erişmesi için izin ister. Hesabınızı seçip izni siz verirsiniz. \"Google bu uygulamayı doğrulamadı\" uyarısı çıkarsa bunun nedeni kodun size özel olmasıdır: yalnızca bu, kendi oluşturduğunuz projeyse Gelişmiş (Advanced) bağlantısından devam edin.", "", ""),
    ("Adresleri alın", "Alttaki Yürütme günlüğünde (Execution log) formun düzenleme ve paylaşma adresleri yazar.", "Adresler burada", "text=/Yürütme günlüğü|Execution log/i"),
]


def google_form_betigi(baslik: str, sorular: list | None = None, sorular_dosyasi: str = "", aciklama: str = "", sinav: bool = False, eposta: bool = False,
                       tek_yanit: bool = False, karistir: bool = False, tablo: bool = False, yayimla: bool = True, tesekkur: str = "") -> str:
    s = sorulari_al(sorular, sorular_dosyasi)
    uyari = []
    if sinav:
        for x in gercek(s):
            if x.get("secenekler") and x["dogru"] and not x["puan"]:
                x["puan"] = 1
        bos = [str(i) for i, x in enumerate(gercek(s), 1) if x.get("secenekler") and not x["dogru"]]
        if bos:
            uyari.append(f"Doğru yanıtı yazılmamış seçmeli sorular (puanlanmaz): {', '.join(bos)}")
        if any(x["tur"] == "kisa" and x["dogru"] for x in s):
            uyari.append("Kısa yanıtların doğru cevabı betikle ayarlanamaz. Formda soruyu açıp 'Cevap anahtarı' bölümüne elle yazılır; o zamana kadar elle puanlanır.")
    elif any(x.get("dogru") for x in s):
        uyari.append("Doğru yanıtlar yazılmış ama sinav=false; form puansız anket olur.")
    if tek_yanit:
        uyari.append("Tek yanıt sınırı, yanıtlayanların Google hesabıyla giriş yapmasını gerektirir.")
    if eposta:
        uyari.append("E-posta toplanıyor. Kişisel veri için formun açıklamasında amacı belirtin.")
    veri = {"baslik": baslik.strip(), "aciklama": aciklama, "sinav": sinav, "eposta": eposta, "tekYanit": tek_yanit, "karistir": karistir, "ilerleme": any(x["tur"] == "bolum" for x in s),
            "tablo": tablo, "yayimla": yayimla, "tesekkur": tesekkur, "sorular": [{k: v for k, v in x.items() if k != "sure"} for x in s]}
    # Tablo istenmiyorsa ilgili satırlar da çıkar; Apps Script yetkiyi koddaki servislere bakarak ister.
    kod = (SABLON / "form.gs").read_text(encoding="utf-8")
    if not tablo:
        a, b = kod.index("  if (FORM.tablo) {"), kod.index("  if (FORM.yayimla")
        kod = kod[:a] + kod[b:]
    kod = kod.replace("__BASLIK__", " ".join(baslik.replace("*/", "").split())).replace("__VERI__", gomulu(veri))
    ad = dosya_adi(baslik)
    gs = cikti_yolu(ad + "-google-form", "gs")
    gs.write_text(kod, encoding="utf-8")
    adim = "".join(f"<li><b>{html.escape(b)}</b><p>{html.escape(a)}</p></li>" for b, a, _, _ in ADIMLAR)
    sayfa = (SABLON / "form-kurulum.html").read_text(encoding="utf-8").replace("__BASLIK__", html.escape(baslik)).replace("__ADIMLAR__", adim).replace("__KOD__", html.escape(kod))
    ht = cikti_yolu(ad + "-kurulum", "html")
    ht.write_text(sayfa, encoding="utf-8")
    n = len(gercek(s))
    return "\n".join([
        f"Betik: {gs}", f"Kurulum sayfası (Kodu kopyala düğmesi ve resimli adımlar): {ht}", f"{n} soru, {'puanlı test' if sinav else 'anket'}.",
        *(f"UYARI: {u}" for u in uyari), "", "Kullanıcıya anlatılacak adımlar:", *(f"{i}. {b}. {a}" for i, (b, a, _, _) in enumerate(ADIMLAR, 1)), "",
        "Tarayıcıda gösterme (tarayici_kullan, isaretle eylemi; seçiciyi önce 'alanlar' ile denetle):",
        *(f'- {json.dumps({"eylem": "isaretle", "secici": c, "deger": f"{i}. {e}"}, ensure_ascii=False)}' for i, (_, _, e, c) in enumerate(ADIMLAR, 1) if c)])
