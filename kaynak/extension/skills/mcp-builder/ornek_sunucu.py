"""Örnek MCP sunucusu (resmî Python SDK 2.x). Kurulum: pip install "mcp>=2,<3" httpx"""
import os
from typing import Annotated

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

sunucu = MCPServer("ornek_mcp", instructions="Crossref'te yayın arar.")
OKUR = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True)
ADRES = os.environ.get("CROSSREF_ADRES", "https://api.crossref.org")


async def istek(yol: str, **param) -> dict:
    """Bütün araçların kullandığı tek istek işlevi; hatayı ne yapılacağını söyleyerek çevirir."""
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            y = await c.get(f"{ADRES}/{yol}", params=param)
            y.raise_for_status()
            return y.json()
    except httpx.HTTPStatusError as e:
        kod = e.response.status_code
        ne = {404: "Kayıt yok, DOI'yi denetleyin.", 429: "Çok sık istek; bir dakika sonra deneyin."}.get(kod, "Sonra yeniden deneyin.")
        raise ToolError(f"Crossref {kod} döndürdü. {ne}") from None
    except httpx.TimeoutException:
        raise ToolError("Crossref 30 saniyede yanıt vermedi. adet değerini küçültün.") from None
    except httpx.TransportError:
        raise ToolError("Crossref'e bağlanılamadı. İnternet bağlantısını denetleyin.") from None


@sunucu.tool(annotations=OKUR)
async def crossref_yayin_ara(
    sorgu: Annotated[str, Field(description="Aranacak sözcükler", min_length=2, max_length=200)],
    adet: Annotated[int, Field(description="Kaç sonuç", ge=1, le=50)] = 10,
    bas: Annotated[int, Field(description="Kaçıncı sonuçtan başlansın; sonraki sayfa için", ge=0)] = 0,
) -> dict:
    """Crossref'te yayın arar; başlık, yıl ve DOI döndürür. Tam metin getirmez."""
    m = (await istek("works", query=sorgu, rows=adet, offset=bas))["message"]
    l = [{"baslik": (x.get("title") or ["(başlıksız)"])[0], "yil": x.get("issued", {}).get("date-parts", [[None]])[0][0], "doi": x["DOI"]} for x in m["items"]]
    return {"toplam": m["total-results"], "sonuclar": l, "sonraki": bas + len(l) if bas + len(l) < m["total-results"] else None}


if __name__ == "__main__":
    sunucu.run()  # stdio
