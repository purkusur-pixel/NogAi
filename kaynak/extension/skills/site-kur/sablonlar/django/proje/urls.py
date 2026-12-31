from django.contrib import admin
from django.urls import path

from sayfalar import views

urlpatterns = [
    path("", views.ana_sayfa, name="ana_sayfa"),
    path("saglik", views.saglik),
    path("yonetim/", admin.site.urls),
]
