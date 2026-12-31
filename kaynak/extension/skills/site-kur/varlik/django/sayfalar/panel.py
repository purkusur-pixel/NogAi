"""Yönetim paneli, herkese açık liste sayfaları ve JSON API. Tablolar modellerdeki PANEL bilgisinden okunur."""
import datetime
from decimal import Decimal
from functools import wraps
from urllib.parse import urlencode

from django import forms
from django.apps import apps
from django.contrib.auth import authenticate, login, logout
from django.core.paginator import Paginator
from django.db import models
from django.db.models import F, Func, ProtectedError, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from sayfalar.arama import sade

SAYFA_BOYU = 25


def varliklar() -> dict:
    return {m.PANEL["yol"]: m for m in apps.get_app_config("sayfalar").get_models() if hasattr(m, "PANEL")}


def _model(yol: str, acik: bool = False):
    m = varliklar().get(yol)
    if m is None or (acik and not m.PANEL["acik"]):
        raise Http404
    return m


def _alanlar(m) -> list:
    return [f for f in m._meta.concrete_fields if not f.primary_key]


def _goster(o, f) -> str:
    d = getattr(o, f.name)
    if d is None:
        return ""
    if isinstance(d, bool):
        return "Evet" if d else "Hayır"
    if isinstance(d, Decimal):
        return f"{d:.2f}".replace(".", ",")
    if isinstance(d, datetime.date):
        return d.strftime("%d.%m.%Y")
    return str(d)


def _json(o) -> dict:
    return {"id": o.pk, **{f.attname: getattr(o, f.attname) for f in _alanlar(o)}}


def _dilim(istek, m) -> tuple[list, dict]:
    q, s = istek.GET.get("q", "").strip(), m.objects.order_by("-pk")
    s = s.select_related(*[f.name for f in _alanlar(m) if f.is_relation])
    if q:
        kosul = Q()
        for f in _alanlar(m):
            if isinstance(f, (models.CharField, models.TextField)):
                s = s.alias(**{f"ara_{f.name}": Func(F(f.name), function="sade", output_field=models.TextField())})
                kosul |= Q(**{f"ara_{f.name}__contains": sade(q)})
        s = s.filter(kosul) if kosul else s.none()
    d = Paginator(s, SAYFA_BOYU).get_page(istek.GET.get("sayfa"))
    adres = lambda x: urlencode({"q": q, "sayfa": x})
    return list(d), {"q": q, "sayfa": d.number, "sayfa_sayisi": d.paginator.num_pages,
                     "onceki": adres(d.number - 1) if d.has_previous() else "", "sonraki": adres(d.number + 1) if d.has_next() else ""}


def _sayfa(istek, ad, durum=200, **b):
    yetkili = istek.user.is_authenticated and istek.user.is_staff
    return render(istek, f"panel/{ad}", {"menu": [m.PANEL for m in varliklar().values()], "giris_yapildi": yetkili, **b}, status=durum)


def yonetici(gorunum):
    @wraps(gorunum)
    def _denetle(istek, *a, **k):
        if not (istek.user.is_authenticated and istek.user.is_staff):
            return redirect("/giris?" + urlencode({"sonra": istek.path}))
        return gorunum(istek, *a, **k)
    return _denetle


# ---------------------------------------------------------------- giriş
def giris(istek):
    sonra = istek.POST.get("sonra") or istek.GET.get("sonra", "/panel")
    if istek.method != "POST":
        return _sayfa(istek, "giris.html", sonra=sonra)
    kisi = authenticate(istek, username=istek.POST.get("ad", "").strip(), password=istek.POST.get("parola", ""))
    if kisi is None or not kisi.is_staff:
        return _sayfa(istek, "giris.html", 401, sonra=sonra, hata="Kullanıcı adı veya parola yanlış.")
    login(istek, kisi)
    return redirect(sonra if sonra.startswith("/panel") else "/panel")


@require_POST
def cikis(istek):
    logout(istek)
    return redirect("/")


# ---------------------------------------------------------------- panel
@yonetici
def ana(istek):
    return _sayfa(istek, "ana.html", menu=[{**m.PANEL, "adet": m.objects.count()} for m in varliklar().values()])


@yonetici
def liste(istek, yol):
    m = _model(yol)
    kayit, b = _dilim(istek, m)
    k = [f for f in _alanlar(m) if not isinstance(f, models.TextField)][:6]
    return _sayfa(istek, "liste.html", v=m.PANEL, kolonlar=[f.verbose_name for f in k],
                  satirlar=[{"id": o.pk, "hucreler": [_goster(o, f) for f in k]} for o in kayit], **b)


def _form_sinifi(m):
    tarih = {f.name: forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d") for f in _alanlar(m) if isinstance(f, models.DateField)}
    return forms.modelform_factory(m, fields=[f.name for f in _alanlar(m)], widgets=tarih)


@yonetici
def form(istek, yol, no=None):
    m = _model(yol)
    kayit = get_object_or_404(m, pk=no) if no else None
    f = _form_sinifi(m)(istek.POST or None, instance=kayit)
    ad = m.PANEL["ad"]
    if istek.method == "POST" and f.is_valid():
        f.save()
        return redirect(f"/panel/{yol}")
    return _sayfa(istek, "form.html", 422 if f.errors else 200, v=m.PANEL, form=f, baslik=f"{ad} düzenle" if kayit else f"Yeni {ad}")


@yonetici
def sil(istek, yol, no):
    m = _model(yol)
    kayit = get_object_or_404(m, pk=no)
    if istek.method != "POST":
        return _sayfa(istek, "sil.html", v=m.PANEL, kayit_adi=str(kayit))
    try:
        kayit.delete()
    except ProtectedError:
        return _sayfa(istek, "sil.html", 409, v=m.PANEL, kayit_adi=str(kayit), hata="Başka kayıtlar bunu kullanıyor. Önce onları değiştirin.")
    return redirect(f"/panel/{yol}")


# ---------------------------------------------------------------- herkese açık sayfalar ve API
@require_GET
def acik_liste(istek, yol):
    m = _model(yol, acik=True)
    kayit, b = _dilim(istek, m)
    return _sayfa(istek, "acik_liste.html", v=m.PANEL, satirlar=[{"id": o.pk, "ad": str(o)} for o in kayit], **b)


@require_GET
def acik_ayrinti(istek, yol, no):
    m = _model(yol, acik=True)
    o = get_object_or_404(m, pk=no)
    return _sayfa(istek, "acik_ayrinti.html", v=m.PANEL, kayit_adi=str(o), alanlar=[{"etiket": f.verbose_name, "deger": d} for f in _alanlar(m) if (d := _goster(o, f))])


@require_GET
def api_liste(istek, yol):
    kayit, b = _dilim(istek, _model(yol, acik=True))
    return JsonResponse({"kayitlar": [_json(o) for o in kayit], "sayfa": b["sayfa"], "sayfa_sayisi": b["sayfa_sayisi"]})


@require_GET
def api_kayit(istek, yol, no):
    return JsonResponse(_json(get_object_or_404(_model(yol, acik=True), pk=no)))
