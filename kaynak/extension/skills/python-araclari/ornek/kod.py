import os, json

def topla( a,b ):
    """İki sayıyı toplar."""
    return a+b

def kullanilmayan(x):
    y = 5
    return x*2

def ortalama(sayilar):
    if not sayilar:
        return 0
    toplam = 0
    for s in sayilar:
        toplam = topla(toplam, s)
    return toplam / len(sayilar)

print(ortalama([1,2,3]))
