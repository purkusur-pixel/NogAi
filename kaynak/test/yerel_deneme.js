'use strict';
// Gerçek codex programını sahte model sunucusuyla dener. node test/yerel_deneme.js <node_modules/.bin klasörü>
const http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), assert = require('assert');
const { Ajan } = require('../extension/lib/ajan');
const yerel = require('../extension/lib/yerel');
const BIN = path.resolve(process.argv[2]), kayit = [];
const kok = fs.mkdtempSync(path.join(os.homedir(), 'evren-yd-')), ev = path.join(kok, 'ev'), proje = path.join(kok, 'proje');
fs.mkdirSync(path.join(ev, '.codex'), { recursive: true }); fs.mkdirSync(proje);
const sse = (y, l) => { y.writeHead(200, { 'Content-Type': 'text/event-stream' }); for (const e of l) y.write(`event: ${e.type}\ndata: ${JSON.stringify(e)}\n\n`); y.end(); };
const ARG = JSON.stringify({ yol: 'not.txt', icerik: 'merhaba', neden: 'deneme' });
const s = http.createServer(async (q, y) => {
  let g = ''; for await (const b of q) g += b;
  let j = {}; try { j = JSON.parse(g); } catch { /* boş */ }
  if (q.url.includes('/responses')) {
    kayit.push({ t: 'codex', j });
    const son = (j.input || []).at(-1) || {}, duz = JSON.stringify(j.tools || []);
    const ns = (j.tools || []).find((t) => t.type === 'namespace' && /evren/.test(t.name)), tek = (j.tools || []).find((t) => /dosya_yaz$/.test(t.name || ''));
    const cagir = (ns || tek) && /DOSYA/.test(JSON.stringify(son));
    const oge = cagir ? { type: 'function_call', id: 'fc1', call_id: 'c1', name: tek ? tek.name : 'dosya_yaz', ...(ns ? { namespace: ns.name } : {}), arguments: ARG } : { type: 'message', id: 'msg1', role: 'assistant', content: [{ type: 'output_text', text: 'Bitti: tamam.' }] };
    void duz;
    return sse(y, [{ type: 'response.created', response: { id: 'r1' } }, { type: 'response.output_item.done', output_index: 0, item: oge }, { type: 'response.completed', response: { id: 'r1', usage: { input_tokens: 150, input_tokens_details: { cached_tokens: 50 }, output_tokens: 10, output_tokens_details: { reasoning_tokens: 0 }, total_tokens: 160 } } }]);
  }
  y.writeHead(q.method === 'HEAD' ? 200 : 404); y.end('{}');
});
s.listen(0, '127.0.0.1', async () => {
  const a = `http://127.0.0.1:${s.address().port}`;
  Object.assign(process.env, { HOME: ev, SAHTE: 'sahte', NO_PROXY: '127.0.0.1', DISABLE_TELEMETRY: '1' });
  for (const k of ['CODEX_HOME']) delete process.env[k];
  fs.writeFileSync(path.join(kok, 'codex'), `#!/bin/sh\nexec "${BIN}/codex" -c model_provider=sahte -c model_providers.sahte.name=sahte -c model_providers.sahte.base_url=${a}/v1 -c model_providers.sahte.env_key=SAHTE -c model_providers.sahte.wire_api=responses "$@"\n`, { mode: 0o755 });
  for (const [id, program, model] of [['codex-yerel', path.join(kok, 'codex'), 'gpt-5']]) {
    if (process.argv[3] && !id.startsWith(process.argv[3])) continue;
    const ogeler = [], onaylar = [];
    const ajan = new Ajan({ kok: proje, izinliAraclar: new Set(), rag: { motor: 'kapali' }, python: { yol: () => 'python3' }, skiller: { etkinler: () => [], aracHaritasi: () => new Map() },
      ayarlar: { v: { ciktiKlasoru: 'c', rag: { motor: 'kapali' }, enCokAdim: 10, onayKipi: 'sor', kip: 'hizli', calisma: 'kod' } },
      kopru: { oge: (o) => { if (!ogeler.includes(o)) ogeler.push(o); }, plan() {}, onay: async (o) => { onaylar.push(o.onay.baslik); await new Promise((r) => setTimeout(r, 1500)); return { izin: true }; } } });
    const m = [{ role: 'user', content: 'DOSYA yaz' }], baglam = {};
    const ortak = { id, ajan, mesajlar: m, sinyal: new AbortController().signal, baglam, klasor: path.join(kok, 'yerel', id), program, model, ad: id };
    try {
      const k = await yerel.tur(ortak);
      console.log(id, 'kullanım', k, 'oturum', baglam[id].oturum, 'onay', onaylar, ogeler.map((o) => `${o.tip}:${o.durum || o.metin}`));
      assert.equal(fs.readFileSync(path.join(proje, 'not.txt'), 'utf8'), 'merhaba'); assert.equal(onaylar.length, 1); assert.equal(m.at(-1).content, 'Bitti: tamam.');
      fs.rmSync(path.join(proje, 'not.txt'));
      const ilk = baglam[id].oturum; m.push({ role: 'user', content: 'ikinci soru' });
      await yerel.tur(ortak);
      const g = kayit.filter((x) => id.startsWith(x.t)).at(-1).j;
      assert.equal(baglam[id].oturum, ilk); assert(/DOSYA yaz/.test(JSON.stringify(g)) && /ikinci soru/.test(JSON.stringify(g)), 'sürdürme');
      console.log(id, 'araçlar', (g.tools || []).map((t) => t.name || t.type).join(' ').slice(0, 900), '| istek boyu', JSON.stringify(g).length);
      console.log(id, 'tamam');
    } catch (e) { process.exitCode = 1; console.log(id, 'HATA', e.message); const g = kayit.filter((x) => id.startsWith(x.t)).at(-1)?.j; if (g) console.log(JSON.stringify(g.tools || []).slice(0, 1500), JSON.stringify((g.input || g.messages || []).at(-1)).slice(0, 600)); }
  }
  s.close(); s.closeAllConnections(); fs.rmSync(kok, { recursive: true, force: true });
});
