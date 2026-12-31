from django.conf import settings


def site(istek):
    """Bütün şablonlarda kullanılan site bilgisi."""
    return {"site": settings.SITE}
