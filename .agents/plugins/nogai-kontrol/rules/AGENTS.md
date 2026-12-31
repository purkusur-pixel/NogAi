# NogAi Studio MCP Kontrol Kuralları

- NogAi Studio'yu kontrol ederken kabuktan süreç öldürme (`taskkill`/`Stop-Process`) yerine her zaman `nogai-kontrol` MCP sunucusunun araçlarını (`nogai_durum`, `nogai_uygulama_yonet`, `nogai_sohbet_gonder`, `nogai_arac_calistir`, `nogai_skill_yonet`, `nogai_ayar_ve_model`, `nogai_kod_calistir`) kullan.
- `kaynak/extension` altında NogAi Studio kaynak kodunu düzenlediğinde kurulu masaüstü uygulamasına anında yansıtmak için `nogai_uygulama_yonet(eylem="kurulu_yamala")` ve sürüm paketlerini güncellemek için `nogai_guncelleme(eylem="surum_paketle")` aracını kullan.
