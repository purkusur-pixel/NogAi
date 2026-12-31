from django.http import JsonResponse
from django.shortcuts import render


def ana_sayfa(istek):
    return render(istek, "index.html")


def saglik(istek):
    return JsonResponse({"durum": "iyi"})
