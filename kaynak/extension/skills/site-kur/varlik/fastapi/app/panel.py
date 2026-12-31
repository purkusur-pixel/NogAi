"""Yönetim paneli, herkese açık liste sayfaları ve JSON API. Tablolar modeller.py içindeki __panel__ bilgisinden okunur."""
import hmac
import math
import os
import secrets
import string
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import partial
from hashlib import sha256
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app import ayarlar, modeller, veritabani
from app.veritabani import Taban, oturum

SAYFA_BOYU = 25
yollar = APIRouter(include_in_schema=False)
api = APIRouter(prefix="/api")
sablonlar = None
parola = ""


# ---------------------------------------------------------------- giriş
class GirisGerekli(Exception):
    pass


def _imza() -> str:
    """Parola .env içinde değişince eski oturumlar geçersiz kalır."""
    return hmac.new(ayarlar.GIZLI_ANAHTAR.encode(), parola.encode(), sha256).hexdigest()


def _parola_oku() -> str:
    """YONETICI_PAROLA tanımlıysa o, değilse veri klasöründeki dosya. Dosya yoksa rastgele parolayla oluşur."""
    if os.environ.get("YONETICI_PAROLA"):
        return os.environ["YONETICI_PAROLA"]
    dosya = ayarlar.VERI_KLASORU / "yonetici-parolasi.txt"
    if not dosya.is_file() or not dosya.read_text(encoding="utf-8").strip():
        dosya.touch(mode=0o600)
        dosya.write_text("".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(16)) + "\n", encoding="utf-8")
    return dosya.read_text(encoding="utf-8").strip()


def girisli(istek: Request) -> bool:
    return hmac.compare_digest(str(istek.session.get("yonetici", "")), _imza())


def yonetici(istek: Request) -> None:
    if not girisli(istek):
        raise GirisGerekli


def csrf(istek: Request) -> str:
    return istek.session.setdefault("csrf", secrets.token_urlsafe(32))


async def csrf_denetle(istek: Request) -> None:
    form = await istek.form()
    if not hmac.compare_digest(str(form.get("csrf", "")).encode(), str(istek.session.get("csrf", "-")).encode()):
        raise HTTPException(403, "Form süresi dolmuş. Sayfayı yenileyip yeniden deneyin.")


@yollar.get("/giris")
def giris_sayfasi(istek: Request, sonra: str = "/panel"):
    return _sayfa(istek, "giris.html", sonra=sonra)


@yollar.post("/giris", dependencies=[Depends(csrf_denetle)])
def giris(istek: Request, ad: str = Form(""), girilen: str = Form("", alias="parola"), sonra: str = Form("/panel")):
    if ad.strip() != "yonetici" or not hmac.compare_digest(girilen.encode(), parola.encode()):
        return _sayfa(istek, "giris.html", 401, sonra=sonra, hata="Kullanıcı adı veya parola yanlış.")
    istek.session.clear()
    istek.session["yonetici"] = _imza()
    # Yalnızca bu sitenin içine döner.
    return RedirectResponse(sonra if sonra.startswith("/panel") else "/panel", 303)


@yollar.post("/cikis", dependencies=[Depends(csrf_denetle)])
def cikis(istek: Request):
    istek.session.clear()
    return RedirectResponse("/", 303)


# ---------------------------------------------------------------- tablo bilgisi
def _varliklar() -> dict:
    return {m.__panel__["yol"]: m for m in Taban.__subclasses__() if hasattr(m, "__panel__")}


def _model(yol: str, acik: bool = False):
    m = _varliklar().get(yol)
    if m is None or (acik and not m.__panel__["acik"]):
        raise HTTPException(404)
    return m


def _kolonlar(m) -> list:
    return [k for k in m.__table__.columns if "etiket" in k.info]


def _goster(o, k) -> str:
    d = getattr(o, k.key)
    if d is None:
        return ""
    if k.foreign_keys:
        return str(getattr(o, k.info["iliski"]) or "")
    if isinstance(d, bool):
        return "Evet" if d else "Hayır"
    if isinstance(d, Decimal):
        return f"{d:.2f}".replace(".", ",")
    if isinstance(d, date):
        return d.strftime("%d.%m.%Y")
    return str(d)


def _json(o) -> dict:
    return {"id": o.id, **{k.key: (str(d) if isinstance(d := getattr(o, k.key), Decimal) else d) for k in _kolonlar(o)}}


def _sorgu(m, q: str):
    s = select(m)
    if q:
        metin = [k for k in _kolonlar(m) if k.info["tur"] in ("metin", "uzun_metin", "secim")]
        s = s.where(or_(*[func.sade(k).contains(veritabani.sade(q), autoescape=True) for k in metin])) if metin else s.where(False)
    return s


def _dilim(o: Session, m, q: str, sayfa: int) -> tuple[list, dict]:
    s = _sorgu(m, q)
    n = max(1, math.ceil(o.scalar(select(func.count()).select_from(s.subquery())) / SAYFA_BOYU))
    sayfa = min(max(1, sayfa), n)
    kayit = list(o.scalars(s.order_by(m.id.desc()).offset((sayfa - 1) * SAYFA_BOYU).limit(SAYFA_BOYU)))
    adres = lambda x: urlencode({"q": q, "sayfa": x})
    return kayit, {"q": q, "sayfa": sayfa, "sayfa_sayisi": n, "onceki": adres(sayfa - 1) if sayfa > 1 else "", "sonraki": adres(sayfa + 1) if sayfa < n else ""}


def _sayfa(istek: Request, ad: str, durum: int = 200, **b):
    if not ad.startswith("acik_"):
        b = {"menu": [m.__panel__ for m in _varliklar().values()], "giris_yapildi": girisli(istek), "csrf": csrf(istek), **b}
    return sablonlar.TemplateResponse(istek, f"panel/{ad}", b, status_code=durum)


# ---------------------------------------------------------------- panel
panel = APIRouter(prefix="/panel", dependencies=[Depends(yonetici)], include_in_schema=False)


@panel.get("")
def ana(istek: Request, o: Session = Depends(oturum)):
    menu = [{**m.__panel__, "adet": o.scalar(select(func.count()).select_from(m))} for m in _varliklar().values()]
    return _sayfa(istek, "ana.html", menu=menu)


@panel.get("/{yol}")
def liste(istek: Request, yol: str, q: str = "", sayfa: int = 1, o: Session = Depends(oturum)):
    m = _model(yol)
    kayit, b = _dilim(o, m, q.strip(), sayfa)
    k = [x for x in _kolonlar(m) if x.info["tur"] != "uzun_metin"][:6]
    return _sayfa(istek, "liste.html", v=m.__panel__, kolonlar=[x.info["etiket"] for x in k],
                  satirlar=[{"id": x.id, "hucreler": [_goster(x, y) for y in k]} for x in kayit], **b)


def _form(istek, o, m, kayit, degerler=None, hatalar=None):
    alanlar = []
    for k in _kolonlar(m):
        if degerler is not None:
            d = degerler.get(k.key, "")
        else:
            d = getattr(kayit, k.key) if kayit else None
            d = "" if d is None else ("1" if d else "") if isinstance(d, bool) else str(d)
        sec = None
        if k.foreign_keys:
            hedef = getattr(m, k.info["iliski"]).property.mapper.class_
            sec = [(str(x.id), str(x)) for x in o.scalars(select(hedef).order_by(hedef.id.desc()))]
        elif "secenekler" in k.info:
            sec = [(x, x) for x in k.info["secenekler"]]
        alanlar.append({"kim": k.key, "etiket": k.info["etiket"], "tur": k.info["tur"], "zorunlu": not k.nullable and k.info["tur"] != "evet_hayir",
                        "deger": d, "secenekler": sec, "hata": (hatalar or {}).get(k.key)})
    ad = m.__panel__["ad"]
    return _sayfa(istek, "form.html", 422 if hatalar else 200, v=m.__panel__, alanlar=alanlar, baslik=f"{ad}: {kayit}" if kayit else f"Yeni {ad}")


def _coz(o: Session, m, form) -> tuple[dict, dict, dict]:
    ham, deger, hata = {}, {}, {}
    for k in _kolonlar(m):
        t, x = k.info["tur"], str(form.get(k.key) or "").strip()
        ham[k.key] = x
        if t == "evet_hayir":
            deger[k.key] = x == "1"
            continue
        if not x:
            deger[k.key] = None
            if not k.nullable:
                hata[k.key] = "Bu alan zorunlu."
            continue
        try:
            if k.foreign_keys:
                deger[k.key] = int(x)
                if not o.get(getattr(m, k.info["iliski"]).property.mapper.class_, int(x)):
                    raise ValueError
            elif t == "sayi":
                deger[k.key] = int(x)
                if abs(deger[k.key]) > 2**53:
                    raise ValueError
            elif t == "ondalik":
                d = Decimal(x.replace(",", "."))
                if not d.is_finite() or abs(d) >= 10**10:
                    raise ValueError
                deger[k.key] = d.quantize(Decimal("0.01"))
            elif t == "tarih":
                deger[k.key] = date.fromisoformat(x)
            elif t == "secim" and x not in k.info["secenekler"]:
                raise ValueError
            elif t == "metin" and len(x) > 200:
                hata[k.key] = "En çok 200 karakter."
            else:
                deger[k.key] = x
        except (ValueError, InvalidOperation):
            hata[k.key] = "Geçerli bir değer girin."
    return ham, deger, hata


@panel.get("/{yol}/yeni")
def yeni(istek: Request, yol: str, o: Session = Depends(oturum)):
    return _form(istek, o, _model(yol), None)


@panel.get("/{yol}/{no}")
def duzenle(istek: Request, yol: str, no: int, o: Session = Depends(oturum)):
    m = _model(yol)
    return _form(istek, o, m, o.get(m, no) or _yok())


def _yok():
    raise HTTPException(404)


@panel.post("/{yol}/{no}", dependencies=[Depends(csrf_denetle)])
@panel.post("/{yol}/yeni", dependencies=[Depends(csrf_denetle)])
async def kaydet(istek: Request, yol: str, no: int | None = None, o: Session = Depends(oturum)):
    m = _model(yol)
    kayit = (o.get(m, no) or _yok()) if no is not None else None
    ham, deger, hata = _coz(o, m, await istek.form())
    if hata:
        return _form(istek, o, m, kayit, ham, hata)
    if kayit is None:
        o.add(m(**deger))
    else:
        for a, d in deger.items():
            setattr(kayit, a, d)
    o.commit()
    return RedirectResponse(f"/panel/{yol}", 303)


@panel.get("/{yol}/{no}/sil")
def sil_sor(istek: Request, yol: str, no: int, o: Session = Depends(oturum)):
    m = _model(yol)
    return _sayfa(istek, "sil.html", v=m.__panel__, kayit_adi=str(o.get(m, no) or _yok()))


@panel.post("/{yol}/{no}/sil", dependencies=[Depends(csrf_denetle)])
def sil(istek: Request, yol: str, no: int, o: Session = Depends(oturum)):
    m = _model(yol)
    kayit = o.get(m, no) or _yok()
    ad = str(kayit)
    try:
        o.delete(kayit)
        o.commit()
    except IntegrityError:
        o.rollback()
        return _sayfa(istek, "sil.html", 409, v=m.__panel__, kayit_adi=ad, hata="Başka kayıtlar bunu kullanıyor. Önce onları değiştirin.")
    return RedirectResponse(f"/panel/{yol}", 303)


# ---------------------------------------------------------------- herkese açık sayfalar ve API
def acik_liste(yol: str, istek: Request, q: str = "", sayfa: int = 1, o: Session = Depends(oturum)):
    m = _model(yol, acik=True)
    kayit, b = _dilim(o, m, q.strip(), sayfa)
    return _sayfa(istek, "acik_liste.html", v=m.__panel__, satirlar=[{"id": x.id, "ad": str(x)} for x in kayit], **b)


def acik_ayrinti(yol: str, istek: Request, no: int, o: Session = Depends(oturum)):
    m = _model(yol, acik=True)
    x = o.get(m, no) or _yok()
    return _sayfa(istek, "acik_ayrinti.html", v=m.__panel__, kayit_adi=str(x),
                  alanlar=[{"etiket": k.info["etiket"], "deger": d} for k in _kolonlar(m) if (d := _goster(x, k))])


@api.get("/{yol}")
def api_liste(yol: str, q: str = "", sayfa: int = 1, o: Session = Depends(oturum)):
    kayit, b = _dilim(o, _model(yol, acik=True), q.strip(), sayfa)
    return {"kayitlar": [_json(x) for x in kayit], "sayfa": b["sayfa"], "sayfa_sayisi": b["sayfa_sayisi"]}


@api.get("/{yol}/{no}")
def api_kayit(yol: str, no: int, o: Session = Depends(oturum)):
    m = _model(yol, acik=True)
    return _json(o.get(m, no) or _yok())


def bagla(app: FastAPI, sablon) -> None:
    global sablonlar, parola
    sablonlar, parola = sablon, _parola_oku()
    veritabani.guncelle()
    app.add_middleware(SessionMiddleware, secret_key=ayarlar.GIZLI_ANAHTAR, same_site="lax", https_only=os.environ.get("HTTPS_ZORUNLU") == "1")

    @app.exception_handler(GirisGerekli)
    async def _girise(istek: Request, _):
        return RedirectResponse("/giris?" + urlencode({"sonra": istek.url.path}), 303)

    for yol, m in _varliklar().items():
        if m.__panel__["acik"]:
            yollar.add_api_route(f"/{yol}", partial(acik_liste, yol))
            yollar.add_api_route(f"/{yol}/{{no}}", partial(acik_ayrinti, yol))
    app.include_router(api)
    app.include_router(panel)
    app.include_router(yollar)
