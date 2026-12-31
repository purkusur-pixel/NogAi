"""İlk yönetici hesabı. Hiç kullanıcı yoksa "yonetici" adıyla açılır; sonra parolası /yonetim sayfasından değiştirilir."""
import os
import secrets
import string

from django.conf import settings


def ac(sender, **_):
    from django.contrib.auth import get_user_model

    Kullanici = get_user_model()
    if Kullanici.objects.exists():
        return
    parola = os.environ.get("YONETICI_PAROLA", "")
    if not parola:
        parola = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(16))
        dosya = settings.VERI_KLASORU / "yonetici-parolasi.txt"
        dosya.touch(mode=0o600)
        dosya.write_text(parola + "\n", encoding="utf-8")
    Kullanici.objects.create_superuser("yonetici", password=parola)
