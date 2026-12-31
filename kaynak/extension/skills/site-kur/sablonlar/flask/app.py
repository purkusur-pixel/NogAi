from flask import Flask, render_template, request

import ayarlar

app = Flask(__name__)
app.config.update(
    SECRET_KEY=ayarlar.GIZLI_ANAHTAR,
    TEMPLATES_AUTO_RELOAD=ayarlar.GELISTIRME,
    TRUSTED_HOSTS=ayarlar.IZINLI_ADRESLER,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=20 * 1024 * 1024,
)


@app.context_processor
def site_bilgisi():
    return {"site": ayarlar.SITE}


@app.before_request
def adres_denetimi():
    request.host  # izinli olmayan adreslerde 400 döndürür


@app.after_request
def guvenlik_basliklari(yanit):
    yanit.headers["X-Content-Type-Options"] = "nosniff"
    yanit.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if not ayarlar.GELISTIRME:
        yanit.headers["X-Frame-Options"] = "SAMEORIGIN"
    return yanit


@app.get("/")
def ana_sayfa():
    return render_template("index.html")


@app.get("/saglik")
def saglik():
    return {"durum": "iyi"}


@app.errorhandler(404)
def bulunamadi(hata):
    return render_template("404.html"), 404
