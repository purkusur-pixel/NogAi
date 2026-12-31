// Siteyi yalnızca bu bilgisayarda, kendi penceresinde çalıştırır. Pencere kapanınca durur.
import { spawn } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';

const ad = process.argv[2];
const veri = path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), '.local/share'), ad);
fs.mkdirSync(veri, { recursive: true });
const gizli = path.join(veri, 'gizli.txt');
if (!fs.existsSync(gizli)) fs.writeFileSync(gizli, crypto.randomBytes(32).toString('hex'));

const port = await new Promise((coz) => { const s = net.createServer().listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => coz(p)); }); });
Object.assign(process.env, { PORT: String(port), HOST: '127.0.0.1', IZINLI_ADRESLER: '127.0.0.1', VERI_KLASORU: veri, GELISTIRME: '0',
  GIZLI_ANAHTAR: fs.readFileSync(gizli, 'utf8'), NODE_ENV: 'production' });
await import('./uygulama/sunucu.js');

const adres = `http://127.0.0.1:${port}`;
if (process.env.PENCERESIZ !== '1') {
  const adaylar = process.platform === 'win32'
    ? ['ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'].filter((k) => process.env[k]).flatMap((k) => [
      path.join(process.env[k], 'Microsoft/Edge/Application/msedge.exe'), path.join(process.env[k], 'Google/Chrome/Application/chrome.exe')])
    : ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/microsoft-edge'];
  const tarayici = adaylar.find((a) => fs.existsSync(a));
  if (tarayici) spawn(tarayici, [`--app=${adres}`, `--user-data-dir=${path.join(veri, 'pencere')}`, '--no-first-run']).on('exit', () => process.exit(0));
  else console.log(`Tarayıcıda açın: ${adres}`);
}
