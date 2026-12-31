from django.urls import path

from sayfalar import panel

urlpatterns = [
    path("giris", panel.giris),
    path("cikis", panel.cikis),
    path("panel", panel.ana),
    path("panel/<slug:yol>", panel.liste),
    path("panel/<slug:yol>/yeni", panel.form),
    path("panel/<slug:yol>/<int:no>", panel.form),
    path("panel/<slug:yol>/<int:no>/sil", panel.sil),
    path("api/<slug:yol>", panel.api_liste),
    path("api/<slug:yol>/<int:no>", panel.api_kayit),
]
for yol, m in panel.varliklar().items():
    if m.PANEL["acik"]:
        urlpatterns += [path(yol, panel.acik_liste, {"yol": yol}), path(f"{yol}/<int:no>", panel.acik_ayrinti, {"yol": yol})]
