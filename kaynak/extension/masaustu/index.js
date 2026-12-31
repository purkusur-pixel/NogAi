'use strict';
// Claude Desktop'ın başlattığı küçük aracı: gelen MCP iletilerini bu bilgisayarda açık olan NogAi Studio'ya aktarır.
// Dosya okumaz, komut çalıştırmaz, internete bağlanmaz. Bütün işler ve onaylar NogAi Studio'dadır.
const fs = require('fs');
const http = require('http');
const path = require('path');
const readline = require('readline');

const HAZIR = JSON.parse(fs.readFileSync(path.join(__dirname, 'araclar.json'), 'utf8'));
const KAPALI = 'NogAi Studio açık değil veya Claude Desktop bağlantısı kapalı. Kullanıcıdan NogAi Studio\'yu açmasını, gerekirse Ayarlar > Claude Desktop sayfasından bağlantıyı açmasını iste, sonra yeniden dene.';
const yaz = (m) => process.stdout.write(JSON.stringify(m) + '\n');
let eskiListe = false;

/** Adres ve belirteç her açılışta değişir; bu yüzden her çağrıda yeniden okunur. */
function baglanti() {
  try {
    const b = JSON.parse(fs.readFileSync(process.env.NOGAI_BAGLANTI, 'utf8')), m = /^http:\/\/127\.0\.0\.1:(\d+)\/mcp$/.exec(b.adres);
    if (m && /^[0-9a-f]{64}$/.test(b.belirtec)) return { port: Number(m[1]), belirtec: b.belirtec };
  } catch { /* NogAi Studio kapalı */ }
  throw new Error(KAPALI);
}

function ilet(m) {
  return new Promise((coz, at) => {
    const b = baglanti(), g = Buffer.from(JSON.stringify(m));
    const q = http.request({ host: '127.0.0.1', port: b.port, path: '/mcp', method: 'POST', agent: false, headers: { 'Content-Type': 'application/json', 'Content-Length': g.length, Authorization: `Bearer ${b.belirtec}` } }, (y) => {
      const p = [];
      y.on('data', (d) => p.push(d)); y.on('error', () => at(new Error(KAPALI)));
      y.on('end', () => {
        const t = Buffer.concat(p).toString('utf8');
        if (y.statusCode !== 200) return at(new Error(KAPALI));
        try { coz(JSON.parse(/event-stream/.test(y.headers['content-type']) ? t.split('\n').find((s) => s.startsWith('data: ')).slice(6) : t)); } catch { at(new Error('NogAi Studio yanıtı yarıda kesildi. Uygulama kapanmış olabilir.')); }
      });
    });
    q.on('error', () => at(new Error(KAPALI)));
    q.end(g);
  });
}

async function isle(m) {
  if (m.id === undefined || !m.method) return;               // bildirimler yanıt beklemez
  const yanit = (result) => yaz({ jsonrpc: '2.0', id: m.id, result });
  if (m.method === 'initialize') return yanit({ protocolVersion: m.params?.protocolVersion || '2025-06-18', capabilities: { tools: { listChanged: true } }, serverInfo: { name: 'nogai-studio', title: 'NogAi Studio', version: HAZIR.surum }, instructions: HAZIR.yonerge });
  if (m.method === 'ping') return yanit({});
  if (m.method === 'tools/list') {
    try { const y = await ilet(m); eskiListe = false; return yaz(y); } catch { eskiListe = true; return yanit({ tools: HAZIR.araclar }); }
  }
  if (m.method === 'tools/call') {
    try {
      yaz(await ilet(m));
      if (eskiListe) { eskiListe = false; yaz({ jsonrpc: '2.0', method: 'notifications/tools/list_changed' }); }
    } catch (e) { yanit({ isError: true, content: [{ type: 'text', text: e.message }] }); }
    return;
  }
  yaz({ jsonrpc: '2.0', id: m.id, error: { code: -32601, message: 'Yöntem yok' } });
}

const kuyruk = new Set();
readline.createInterface({ input: process.stdin }).on('line', (s) => {
  let m; try { m = JSON.parse(s); } catch { return; }
  const p = isle(m).catch((e) => process.stderr.write(e.message + '\n')).finally(() => kuyruk.delete(p));
  kuyruk.add(p);
}).on('close', () => Promise.allSettled([...kuyruk]).then(() => process.exit(0)));
