"""Aramada büyük küçük harf ve Türkçe harf farkını kaldırır."""
_HARF = str.maketrans("çğıöşüâîûİ", "cgiosuaiui")


def sade(s):
    return s if s is None else s.replace("İ", "i").lower().translate(_HARF)


def isleve_ekle(sender, connection, **_):
    if connection.vendor == "sqlite":
        connection.connection.create_function("sade", 1, sade, deterministic=True)
