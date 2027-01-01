'use strict';
// nogai.com.tr — Ana Sayfa + PWA + 256-Bit Sıfır-Sızıntılı P2P Tanıştırma Sunucusu (sıfır npm bağımlılığı).
// Sunucuda anahtar veya sohbet verisi tutulmaz. Yalnızca anonim HMAC oda kimlikleriyle PC ve telefonu tanıştırır.
const http = require('http');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const PORT = Number(process.env.PORT) || 8170;
const HOST = process.env.HOST || '0.0.0.0';
const PUBLIC_DIR = path.join(__dirname, 'public');
const MAX_FRAME = 2 * 1024 * 1024;
const MAX_SOKET = 500;

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.webmanifest': 'application/manifest+json; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
};

// Aktif WebSocket istemcileri ve anonim oda haritası
const soketler = new Set();
const odalar = new Map(); // odaId -> { pc?: client, mobil?: client }

function wsGonder(client, nesne) {
  if (!client || client.kapali) return;
  const payload = Buffer.from(typeof nesne === 'string' ? nesne : JSON.stringify(nesne), 'utf8');
  const len = payload.length;
  let head;
  if (len < 126) {
    head = Buffer.from([0x81, len]);
  } else if (len < 65536) {
    head = Buffer.alloc(4); head[0] = 0x81; head[1] = 126; head.writeUInt16BE(len, 2);
  } else {
    head = Buffer.alloc(10); head[0] = 0x81; head[1] = 127; head.writeBigUInt64BE(BigInt(len), 2);
  }
  try { client.socket.write(Buffer.concat([head, payload])); } catch { wsTemizle(client); }
}

function wsPong(client, veri) {
  if (!client || client.kapali) return;
  const len = Math.min(veri.length, 125);
  try { client.socket.write(Buffer.concat([Buffer.from([0x8A, len]), veri.subarray(0, len)])); } catch { /* yoksay */ }
}

function wsTemizle(client) {
  if (!client || client.kapali) return;
  client.kapali = true;
  soketler.delete(client);
  for (const odaId of client.odalar) {
    const o = odalar.get(odaId);
    if (!o) continue;
    if (o[client.rol] === client) {
      delete o[client.rol];
      const diger = o[client.rol === 'pc' ? 'mobil' : 'pc'];
      if (diger) wsGonder(diger, { t: 'karsiKoptu', oda: odaId });
    }
    if (!o.pc && !o.mobil) odalar.delete(odaId);
  }
  client.odalar.clear();
  try { client.socket.destroy(); } catch { /* yoksay */ }
}

function wsMesajIsle(client, raw) {
  let m;
  try { m = JSON.parse(raw); } catch { return; }
  if (!m || typeof m.t !== 'string') return;

  if (m.t === 'katil') {
    const rol = m.rol === 'pc' ? 'pc' : m.rol === 'mobil' ? 'mobil' : '';
    const liste = Array.isArray(m.odalar) ? m.odalar.slice(0, 5).filter((x) => /^[0-9a-f]{16,64}$/i.test(String(x))) : [];
    if (!rol || !liste.length) return;
    // Eski oda kayıtlarını temizle
    for (const eski of client.odalar) {
      const o = odalar.get(eski);
      if (o && o[client.rol] === client) { delete o[client.rol]; if (!o.pc && !o.mobil) odalar.delete(eski); }
    }
    client.odalar.clear();
    client.rol = rol;
    for (const odaId of liste) {
      let o = odalar.get(odaId);
      if (!o) { o = {}; odalar.set(odaId, o); }
      o[rol] = client;
      client.odalar.add(odaId);
      if (o.pc && o.mobil) {
        wsGonder(o.pc, { t: 'eslesti', oda: odaId });
        wsGonder(o.mobil, { t: 'eslesti', oda: odaId });
      }
    }
    return;
  }

  if ((m.t === 'ilet' || m.t === 'kopru') && typeof m.oda === 'string') {
    const o = odalar.get(m.oda);
    if (!o || o[client.rol] !== client) return;
    const hedef = o[client.rol === 'pc' ? 'mobil' : 'pc'];
    if (!hedef) return;
    if (m.t === 'ilet' && typeof m.zarf === 'string' && m.zarf.length < MAX_FRAME) {
      wsGonder(hedef, { t: 'ilet', oda: m.oda, zarf: m.zarf });
    } else if (m.t === 'kopru' && typeof m.paket === 'string' && m.paket.length < MAX_FRAME) {
      wsGonder(hedef, { t: 'kopru', oda: m.oda, paket: m.paket });
    }
  }
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url || '/', 'http://localhost');
  const yol = decodeURIComponent(url.pathname);

  if (yol === '/saglik') {
    const govde = JSON.stringify({ ok: true, surum: '1.20.0', bagliSoket: soketler.size, aktifOda: odalar.size });
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
    return res.end(govde);
  }

  // SPA yolları: / ve /mobil -> index.html
  let dosyaYol = yol === '/' || yol === '/mobil' || yol === '/mobil/' ? 'index.html' : yol.replace(/^\/+/, '');
  const tam = path.resolve(PUBLIC_DIR, dosyaYol);
  if (!tam.startsWith(PUBLIC_DIR + path.sep) && tam !== PUBLIC_DIR) {
    res.writeHead(403); return res.end('Yasak');
  }
  if (!fs.existsSync(tam) || fs.statSync(tam).isDirectory()) {
    const idx = path.join(PUBLIC_DIR, 'index.html');
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache' });
    return fs.createReadStream(idx).pipe(res);
  }
  const uz = path.extname(tam).toLowerCase();
  const taze = ['.html', '.js', '.css', '.webmanifest'].includes(uz);
  res.writeHead(200, {
    'Content-Type': MIME[uz] || 'application/octet-stream',
    'Cache-Control': taze ? 'no-cache' : 'public, max-age=604800',
    'X-Content-Type-Options': 'nosniff',
  });
  fs.createReadStream(tam).pipe(res);
});

server.on('upgrade', (req, socket) => {
  const url = new URL(req.url || '/', 'http://localhost');
  if (url.pathname !== '/ws' || soketler.size >= MAX_SOKET) {
    socket.write('HTTP/1.1 404 Not Found\r\n\r\n');
    return socket.destroy();
  }
  const key = req.headers['sec-websocket-key'];
  if (!key) { socket.destroy(); return; }
  const accept = crypto.createHash('sha1').update(key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
  socket.write(
    'HTTP/1.1 101 Switching Protocols\r\n' +
    'Upgrade: websocket\r\n' +
    'Connection: Upgrade\r\n' +
    `Sec-WebSocket-Accept: ${accept}\r\n\r\n`
  );
  const client = { socket, rol: '', odalar: new Set(), tampon: Buffer.alloc(0), kapali: false, son: Date.now() };
  soketler.add(client);

  socket.on('data', (chunk) => {
    client.son = Date.now();
    client.tampon = Buffer.concat([client.tampon, chunk]);
    if (client.tampon.length > MAX_FRAME + 1024) return wsTemizle(client);
    while (client.tampon.length >= 2) {
      const b0 = client.tampon[0], b1 = client.tampon[1];
      const opcode = b0 & 0x0f;
      const masked = (b1 & 0x80) !== 0;
      let len = b1 & 0x7f, off = 2;
      if (len === 126) {
        if (client.tampon.length < 4) return;
        len = client.tampon.readUInt16BE(2); off = 4;
      } else if (len === 127) {
        if (client.tampon.length < 10) return;
        len = Number(client.tampon.readBigUInt64BE(2)); off = 10;
      }
      if (len > MAX_FRAME) return wsTemizle(client);
      const maskLen = masked ? 4 : 0;
      if (client.tampon.length < off + maskLen + len) return;
      const payload = Buffer.from(client.tampon.subarray(off + maskLen, off + maskLen + len));
      if (masked) {
        const mask = client.tampon.subarray(off, off + 4);
        for (let i = 0; i < payload.length; i++) payload[i] ^= mask[i & 3];
      }
      client.tampon = client.tampon.subarray(off + maskLen + len);
      if (opcode === 0x8) return wsTemizle(client);
      if (opcode === 0x9) { wsPong(client, payload); continue; }
      if (opcode === 0x1 || opcode === 0x2) wsMesajIsle(client, payload.toString('utf8'));
    }
  });
  socket.on('close', () => wsTemizle(client));
  socket.on('error', () => wsTemizle(client));
});

// 60 sn'de bir ölü bağlantıları temizle
setInterval(() => {
  const simdi = Date.now();
  for (const c of soketler) {
    if (simdi - c.son > 180000) wsTemizle(c);
  }
}, 60000).unref();

server.listen(PORT, HOST, () => {
  console.log(`NogAi sunucusu dinliyor: http://${HOST}:${PORT} (sifir bagimlilik, zero-knowledge P2P)`);
});
