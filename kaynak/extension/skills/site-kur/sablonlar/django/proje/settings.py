"""Ayarlar ortam değişkenlerinden veya .env dosyasından okunur. Gizli değerleri koda yazmayın."""
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_yukle(dosya: Path) -> None:
    if dosya.is_file():
        for satir in dosya.read_text(encoding="utf-8-sig").splitlines():
            ad, esit, deger = satir.partition("=")
            if esit and not ad.lstrip().startswith("#"):
                os.environ.setdefault(ad.strip(), deger.strip().strip("\"'"))


_env_yukle(BASE_DIR / ".env")

DEBUG = os.environ.get("GELISTIRME") == "1"
SECRET_KEY = os.environ.get("GIZLI_ANAHTAR", "")
ALLOWED_HOSTS = [a.strip() for a in os.environ.get("IZINLI_ADRESLER", "localhost,127.0.0.1").split(",") if a.strip()]
CSRF_TRUSTED_ORIGINS = [f"https://{a}" for a in ALLOWED_HOSTS if a not in ("localhost", "127.0.0.1", "*")]
VERI_KLASORU = Path(os.environ.get("VERI_KLASORU") or BASE_DIR / "veri")
VERI_KLASORU.mkdir(parents=True, exist_ok=True)
SITE = json.loads((BASE_DIR / "site.json").read_text(encoding="utf-8"))

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "sayfalar",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    *([] if DEBUG else ["django.middleware.clickjacking.XFrameOptionsMiddleware"]),
]

ROOT_URLCONF = "proje.urls"
WSGI_APPLICATION = "proje.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "sayfalar.baglam.site",
            ],
        },
    },
]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": VERI_KLASORU / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{ad}"}
    for ad in ("UserAttributeSimilarityValidator", "MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")
]

LANGUAGE_CODE = "tr"
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "statik-toplu"

# Yayında HTTPS'i öndeki web sunucusu (Caddy, IIS) karşılar ve bu başlığı ekler.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
if os.environ.get("HTTPS_ZORUNLU") == "1":
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
