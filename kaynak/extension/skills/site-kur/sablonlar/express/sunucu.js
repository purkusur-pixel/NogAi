import path from 'node:path';
import express from 'express';
import { GELISTIRME, HOST, IZINLI_ADRESLER, KOK, PORT, SITE } from './ayarlar.js';

const app = express();
app.disable('x-powered-by');
app.set('trust proxy', 'loopback');
app.set('view engine', 'ejs');
app.set('views', path.join(KOK, 'sayfalar'));
app.locals.site = SITE;

app.use((istek, yanit, sonraki) => {
  if (!IZINLI_ADRESLER.includes(istek.hostname) && !IZINLI_ADRESLER.includes('*')) return yanit.status(400).send('Geçersiz adres');
  yanit.set('X-Content-Type-Options', 'nosniff');
  yanit.set('Referrer-Policy', 'strict-origin-when-cross-origin');
  if (!GELISTIRME) yanit.set('X-Frame-Options', 'SAMEORIGIN');
  sonraki();
});
app.use('/static', express.static(path.join(KOK, 'public')));
app.use(express.urlencoded({ extended: false, limit: '1mb' }));

app.get('/', (istek, yanit) => yanit.render('index', { baslik: SITE.baslik }));
app.get('/saglik', (istek, yanit) => yanit.json({ durum: 'iyi' }));

app.use((istek, yanit) => yanit.status(404).render('404', { baslik: 'Sayfa bulunamadı' }));

app.listen(PORT, HOST, (hata) => {
  if (hata) throw hata;
  console.log(`Hazır: http://${HOST}:${PORT}`);
});
