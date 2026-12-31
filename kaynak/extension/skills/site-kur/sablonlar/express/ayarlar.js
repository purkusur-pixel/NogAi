// Ayarlar ortam değişkenlerinden veya .env dosyasından okunur. Gizli değerleri koda yazmayın.
import fs from 'node:fs';
import path from 'node:path';

export const KOK = import.meta.dirname;
const env = path.join(KOK, '.env');
if (fs.existsSync(env)) process.loadEnvFile(env);

export const GELISTIRME = process.env.GELISTIRME === '1';
export const GIZLI_ANAHTAR = process.env.GIZLI_ANAHTAR || '';
export const IZINLI_ADRESLER = (process.env.IZINLI_ADRESLER || 'localhost,127.0.0.1').split(',').map((a) => a.trim()).filter(Boolean);
export const VERI_KLASORU = process.env.VERI_KLASORU || path.join(KOK, 'veri');
export const PORT = Number(process.env.PORT || 3000);
export const HOST = process.env.HOST || '127.0.0.1';
export const SITE = JSON.parse(fs.readFileSync(path.join(KOK, 'site.json'), 'utf8'));
fs.mkdirSync(VERI_KLASORU, { recursive: true });

if (!GIZLI_ANAHTAR) throw new Error('GIZLI_ANAHTAR tanımlı değil. .env.example dosyasını .env adıyla kopyalayıp doldurun.');
