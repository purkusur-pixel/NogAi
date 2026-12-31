---
name: mcp-builder
description: "Bir API'yi veya veriyi Claude, Codex, VS Code gibi programlara bağlayan MCP sunucusu yazdırır ve dener. NogAi Studio'nun kendisine özellik eklemek için değildir."
---

# MCP sunucusu yaz

## Önce doğru yolu seç

- **Özellik NogAi Studio'da kullanılacaksa MCP yazma.** NogAi Studio dış MCP sunucusuna bağlanmaz; `skill_yaz` ile NogAi skill'i yaz.
- Özellik Claude Desktop, Claude Code, Codex, VS Code gibi programlarda kullanılacaksa MCP sunucusu yaz.
- İkisinde de gerekiyorsa asıl işi ayrı bir `.py` modülüne koy, skill ve sunucu onu çağırsın.

## Sıra

1. API'nin resmî belgesini oku (`sayfa_oku`): adresler, kimlik doğrulama, sınırlar, kullanım koşulu. Belgede olmayan adresi uydurma.
2. Araç listesini kullanıcıya göster: ad, ne yapar, okur mu değiştirir mi. En sık gereken 3-8 işle başla.
3. `ornek_sunucu.py` dosyasını oku (`skill_oku`, dosya=ornek_sunucu.py) ve o düzende yaz.
4. Proje klasöründe `python -m venv .venv`, sonra `.venv\Scripts\pip install "mcp>=2,<3" httpx`.
5. `mcp_dene` ile listele, uyarıları gider, her aracı en az bir doğru ve bir hatalı girdiyle çağır. Değiştiren araçları yalnızca deneme verisiyle çağır.
6. Bağlantı ayarını ver (aşağıda).

SDK 2.x'te sınıfın adı `MCPServer` (`mcp.server.mcpserver`). İnternetteki örneklerin çoğu 1.x içindir: `from mcp.server.fastmcp import FastMCP` 2.x'te hata verir.

## Kurallar

- Sunucu adı `servis_mcp`, araç adı `servis_eylem_nesne`: `mevzuat_kanun_ara`.
- Açıklama aracın ne yaptığını ve ne yapmadığını söyler. Her parametrenin açıklaması ve sınırı vardır.
- `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` doğru yazılır.
- Liste döndüren araçta `adet`, `bas` ve yanıtta `toplam`, `sonraki`. Yalnızca gereken alanlar döner; modelin bağlamı sınırlıdır.
- Beklenen hatada `ToolError` ver, iletisi ne yapılacağını söylesin. Başka istisnaların metnini SDK istemciye göstermez.
- Anahtar ortam değişkeninden okunur, koda yazılmaz.
- stdio sunucusunda `print` kullanma, protokolü bozar; günlük için `sys.stderr`.
- Yerel kullanım: stdio. Uzaktan kullanım: `run(transport="streamable-http")`, kimlik doğrulama şart; yerelde yalnızca 127.0.0.1.

## Bağlama

```json
{"mcpServers": {"ornek": {"command": "C:\\proje\\.venv\\Scripts\\python.exe", "args": ["C:\\proje\\sunucu.py"], "env": {"API_ANAHTARI": "..."}}}}
```

Claude Code için: `claude mcp add ornek -- C:\proje\.venv\Scripts\python.exe C:\proje\sunucu.py`. Ayar dosyasını kullanıcıya göster, anahtarı kendisi yazsın.

TypeScript istenirse resmî kılavuz: https://raw.githubusercontent.com/modelcontextprotocol/typescript-sdk/main/README.md
