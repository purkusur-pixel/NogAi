from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import ayarlar

BURASI = Path(__file__).resolve().parent

app = FastAPI(
    title=ayarlar.SITE["baslik"],
    docs_url="/docs" if ayarlar.GELISTIRME else None,
    redoc_url=None,
    openapi_url="/openapi.json" if ayarlar.GELISTIRME else None,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ayarlar.IZINLI_ADRESLER)
app.mount("/static", StaticFiles(directory=BURASI / "static"), name="static")
sablonlar = Jinja2Templates(directory=BURASI / "templates", context_processors=[lambda istek: {"site": ayarlar.SITE}])


@app.middleware("http")
async def guvenlik_basliklari(istek: Request, sonraki):
    yanit = await sonraki(istek)
    yanit.headers["X-Content-Type-Options"] = "nosniff"
    yanit.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if not ayarlar.GELISTIRME:
        yanit.headers["X-Frame-Options"] = "SAMEORIGIN"
    return yanit


@app.get("/", response_class=HTMLResponse)
def ana_sayfa(istek: Request):
    return sablonlar.TemplateResponse(istek, "index.html")


@app.get("/saglik")
def saglik():
    return {"durum": "iyi"}


@app.exception_handler(HTTPException)
async def http_hatasi(istek: Request, hata: HTTPException):
    if hata.status_code == 404 and "text/html" in istek.headers.get("accept", ""):
        return sablonlar.TemplateResponse(istek, "404.html", status_code=404)
    from fastapi.exception_handlers import http_exception_handler
    return await http_exception_handler(istek, hata)
