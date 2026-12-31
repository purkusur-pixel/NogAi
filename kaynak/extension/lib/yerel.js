'use strict';
// Kullanıcının bilgisayarında kurulu resmi komut satırı araçlarını (Codex, Antigravity, GitHub Copilot) ana model olarak çalıştırır.
// Araç değiştirilmeden, belgelenmiş seçenekleriyle başlatılır. Oturum açma aracın kendisinde yapılır; NogAi Studio
// giriş belgelerini okumaz ve saklamaz. Dosya, komut ve skill işleri bu bilgisayardaki MCP sunucusu üzerinden
// NogAi Studio'nun kendi araçlarıyla ve onay ekranıyla yürür.
const crypto = require('crypto');
const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
const { spawn } = require('child_process');
const { calistir, durdur, WIN } = require('./python');

const EV = os.homedir();
const ortamYolu = (ad, ...p) => (process.env[ad] ? [path.join(process.env[ad], ...p)] : []);
const PROGRAM = {
  'codex-yerel': {
    komut: 'codex', giris: 'codex login', adres: 'https://learn.chatgpt.com/docs/codex/cli', yerler: () => [],
    async oturum(kos) { const r = await kos(['login', 'status']), t = r.out + r.err; return { var: r.kod === 0, ucretli: r.kod === 0 && /API key/i.test(t) }; },
  },
  'agy-yerel': {
    komut: 'agy', giris: 'agy', adres: 'https://antigravity.google/docs/cli/install', yerler: () => ortamYolu('LOCALAPPDATA', 'agy', 'bin', 'agy.exe'),
    async oturum(kos) { return { var: (await kos(['login', '--status'])).kod === 0 }; },
  },
  'copilot-yerel': {
    komut: 'copilot', giris: 'copilot login', adres: 'https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/install-copilot-cli', yerler: () => [],
    // Programın oturumu bildiren bir komutu yok; giriş yapılmamışsa ilk istekte kendi hatasını verir.
    async oturum() { return { var: true, belirsiz: true }; },
  },
};

function bul(id, elle) {
  if (elle) { if (!fs.existsSync(elle)) throw new Error(`Program bulunamadı: ${elle}`); return elle; }
  const { komut, yerler } = PROGRAM[id];
  const klasorler = [...(process.env.PATH || process.env.Path || '').split(path.delimiter).filter(path.isAbsolute), ...ortamYolu('APPDATA', 'npm')];
  const adlar = WIN ? ['.exe', '.cmd'].map((u) => komut + u) : [komut];
  return [...klasorler.flatMap((k) => adlar.map((a) => path.join(k, a))), ...yerler()].find((f) => { try { return fs.statSync(f).isFile(); } catch { return false; } }) || '';
}

/** Windows'taki .cmd kısayolları yalnızca cmd.exe ile açılır; tehlikeli karakter içeren argüman reddedilir. */
function komutSatiri(program, argv) {
  if (!WIN || !/\.(cmd|bat)$/i.test(program)) return [program, argv, {}];
  const kotu = [program, ...argv].find((a) => /["%!\r\n^&|<>]/.test(a));
  if (kotu) throw new Error(`Bu değer Windows komutunda kullanılamaz: ${kotu}`);
  return [process.env.ComSpec || 'cmd.exe', ['/d', '/s', '/c', `"${[program, ...argv].map((a) => `"${a}"`).join(' ')}"`], { windowsVerbatimArguments: true }];
}

const ORTAM = () => {
  const e = { ...process.env };
  for (const k of Object.keys(e)) if (/^(ELECTRON_|VSCODE_)/.test(k)) delete e[k];
  return e;
};

const bellek = new Map();
/** Program kurulu mu, oturum açık mı, API anahtarıyla mı (ücretli) çalışıyor? */
async function durum(id, elle, tazele) {
  const e = bellek.get(id);
  if (!tazele && e && e.elle === elle && Date.now() - e.zaman < 60000) return e.d;
  let d;
  try {
    const program = bul(id, elle);
    if (!program) d = { kurulu: false };
    else {
      const kos = (a) => { const [k, v, o] = komutSatiri(program, a); return calistir(k, v, { sure: 20000, ...o }); };
      const [s, o] = await Promise.all([kos(['--version']), PROGRAM[id].oturum(kos)]);
      d = { kurulu: true, program, surum: s.out.trim().split('\n')[0].slice(0, 60), oturum: !!o.var, ucretli: !!o.ucretli, belirsiz: !!o.belirsiz };
    }
  } catch (h) { d = { kurulu: false, hata: h.message }; }
  Object.assign(d, { giris: PROGRAM[id].giris, adres: PROGRAM[id].adres });
  bellek.set(id, { elle, zaman: Date.now(), d });
  return d;
}

const SKILL_ARACI = { type: 'function', function: { name: 'skill_araci', description: "Bir skill'in aracını çalıştırır. Araç adlarını ve girdilerini önce skill_oku verir.", parameters: { type: 'object', properties: { arac: { type: 'string', description: 'Araç adı' }, girdi: { type: 'object', description: 'Aracın girdisi' } }, required: ['arac', 'girdi'] } } };

/** Yalnızca bu bilgisayardan ve yalnızca tek kullanımlık belirteçle erişilen MCP sunucusu. araclar: liste veya listeyi veren işlev. */
async function mcpSunucu(araclar, cagir, { ad: sunucuAdi = 'evren', istek } = {}) {
  const belirtec = crypto.randomBytes(32).toString('hex'), bekleyen = new Set();
  const tamam = (a) => { const x = Buffer.from(String(a || '')), y = Buffer.from('Bearer ' + belirtec); return x.length === y.length && crypto.timingSafeEqual(x, y); };
  const s = http.createServer(async (q, y) => {
    const bitir = (kod, g) => { y.writeHead(kod, g === undefined ? {} : { 'Content-Type': 'application/json' }); y.end(g === undefined ? undefined : JSON.stringify(g)); };
    if (q.headers.origin || !/^127\.0\.0\.1:\d+$/.test(q.headers.host || '') || !tamam(q.headers.authorization)) return bitir(403);
    if (q.method === 'DELETE') return bitir(200);
    if (q.method !== 'POST') return bitir(405);
    let m;
    try { const p = []; let n = 0; for await (const b of q) { if ((n += b.length) > 2e7) return bitir(413); p.push(b); } m = JSON.parse(Buffer.concat(p)); } catch { return bitir(400); }
    if (m.id === undefined) return bitir(202);
    istek?.(m);
    const yanit = (result) => ({ jsonrpc: '2.0', id: m.id, result });
    if (m.method === 'initialize') return bitir(200, yanit({ protocolVersion: m.params?.protocolVersion || '2025-06-18', capabilities: { tools: {} }, serverInfo: { name: sunucuAdi, version: '1' } }));
    if (m.method === 'ping') return bitir(200, yanit({}));
    if (m.method === 'tools/list') return bitir(200, yanit({ tools: (typeof araclar === 'function' ? araclar() : araclar).map(({ function: f }) => ({ name: f.name, description: f.description, inputSchema: f.parameters, ...(f.annotations && { annotations: f.annotations }) })) }));
    if (m.method !== 'tools/call') return bitir(200, { jsonrpc: '2.0', id: m.id, error: { code: -32601, message: 'Yöntem yok' } });
    // Kullanıcı onayı dakikalar sürebilir; bağlantı kopmasın diye akış açık tutulur.
    y.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache' });
    y.write(': bekleyin\n\n');
    const nabiz = setInterval(() => y.write(': bekleyin\n\n'), 10000);
    bekleyen.add(nabiz);
    let r;
    try { r = { content: [{ type: 'text', text: await cagir(m.params.name, m.params.arguments || {}) }] }; } catch (e) { r = { isError: true, content: [{ type: 'text', text: 'Hata: ' + e.message }] }; }
    clearInterval(nabiz); bekleyen.delete(nabiz);
    y.end(`event: message\ndata: ${JSON.stringify(yanit(r))}\n\n`);
  });
  s.requestTimeout = 0;
  await new Promise((c, h) => { s.once('error', h); s.listen(0, '127.0.0.1', c); });
  return { adres: `http://127.0.0.1:${s.address().port}/mcp`, belirtec, kapat() { bekleyen.forEach(clearInterval); s.closeAllConnections(); s.close(); } };
}

const MODEL = /^[\w.:/[\]-]{1,100}$/;
/** Her araç için: başlatma argümanları ve çıktı satırlarının ortak olaylara çevrilmesi. */
const SURUCU = {
  'codex-yerel': {
    hazirla({ klasor, sunucu, model, oturum, sistem }) {
      fs.writeFileSync(path.join(klasor, 'AGENTS.md'), sistem);
      const c = (x) => ['-c', x];
      return { argv: ['exec', ...(oturum ? ['resume'] : ['--sandbox', 'read-only']), '--json', '--skip-git-repo-check', '--ignore-user-config', ...['shell_tool', 'unified_exec', 'view_image', 'apps', 'multi_agent', 'image_generation', 'goals'].flatMap((x) => c(`features.${x}=false`)),
        ...c('sandbox_mode=read-only'), ...c('approval_policy=never'), ...c(`mcp_servers.evren.url=${sunucu.adres}`), ...c('mcp_servers.evren.bearer_token_env_var=EVREN_MCP'), ...c('mcp_servers.evren.tool_timeout_sec=3600'), ...c('mcp_servers.evren.required=true'), ...c('mcp_servers.evren.default_tools_approval_mode=approve'),
        ...(model ? ['--model', model] : []), ...(oturum ? [oturum] : []), '-'], env: {} };
    },
    girdi: (t) => t,
    olay(j, y) {
      if (j.type === 'thread.started') y.oturum(j.thread_id);
      if (j.type === 'item.completed') {
        if (j.item.type === 'agent_message') { y.blok(); y.metin(j.item.text); }
        if (j.item.type === 'reasoning' && j.item.text) { y.blok(); y.dusunce(j.item.text); }
      }
      if (j.type === 'turn.completed') { const u = j.usage || {}, o = u.cached_input_tokens || 0; y.kullanim({ girdi: (u.input_tokens || 0) - o, onbellek: o, cikti: u.output_tokens || 0 }); y.bitti(); }
      if (j.type === 'turn.failed') y.hata(j.error?.message || 'İstek tamamlanamadı.');
      else if (j.type === 'error') y.uyari(j.message);
    },
  },
  'agy-yerel': {
    hazirla({ klasor, sunucu, model, oturum, sistem }) {
      fs.mkdirSync(path.join(klasor, '.agents'), { recursive: true });
      fs.writeFileSync(path.join(klasor, '.agents', 'mcp_config.json'), JSON.stringify({ mcpServers: { evren: { serverUrl: sunucu.adres, headers: { Authorization: `Bearer ${sunucu.belirtec}` }, timeoutSeconds: 3600 } } }), { mode: 0o600 });
      fs.writeFileSync(path.join(klasor, 'AGENTS.md'), sistem);
      const izin = path.join(klasor, 'izin.json');
      fs.writeFileSync(izin, JSON.stringify({ permissions: { allow: ['mcp(evren/*)'] } }));
      return { argv: ['-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--settings', izin, ...(model ? ['--model', model] : []), ...(oturum ? ['--conversation', oturum] : [])], env: {}, sil: path.join(klasor, '.agents', 'mcp_config.json') };
    },
    girdi: (t) => JSON.stringify({ event: 'user', message: { role: 'user', content: t } }) + '\n',
    olay(j, y) {
      const tur = j.event || j.type, v = j.step_update || j.result || j.data || j;
      const id = v.conversation_id || j.conversation_id;
      if (id) y.oturum(id);
      if (tur === 'step_update') { const t = v.text_delta ?? v.agent_response?.text_delta; if (t) y.metin(t); else if (v.status === 'DONE') y.blok(); }
      if (tur === 'result') {
        const u = v.usage || {};
        y.kullanim({ girdi: u.input_tokens || u.prompt_tokens || 0, onbellek: u.cached_input_tokens || 0, cikti: u.output_tokens || 0 });
        if (v.error || /error|fail/i.test(v.status || '')) y.hata(typeof v.error === 'string' ? v.error : v.error?.message || v.status); else { y.yoksa(v.response); y.bitti(); }
      }
    },
  },
  'copilot-yerel': {
    hazirla({ klasor, sunucu, model, oturum, sistem, adlar }) {
      const ayar = path.join(klasor, 'mcp.json');
      fs.writeFileSync(ayar, JSON.stringify({ mcpServers: { evren: { type: 'http', url: sunucu.adres, headers: { Authorization: `Bearer ${sunucu.belirtec}` }, tools: ['*'], timeout: 3600000 } } }), { mode: 0o600 });
      fs.writeFileSync(path.join(klasor, 'AGENTS.md'), sistem);
      return { argv: ['--output-format', 'json', '--stream', 'on', '--additional-mcp-config', `@${ayar}`, '--disable-builtin-mcps', `--available-tools=${adlar.map((a) => `evren-${a}`).join(',')}`, '--allow-tool=evren', '--no-ask-user', '--no-auto-update',
        ...(model ? ['--model', model] : []), ...(oturum ? [`--resume=${oturum}`] : [])], env: {}, sil: ayar };
    },
    girdi: (t) => t,
    olay(j, y) {
      const d = j.data || {};
      if (j.type === 'session.start') y.oturum(d.sessionId);
      if (d.parentToolCallId) return;
      if (j.type === 'assistant.message_start') y.blok();
      if (j.type === 'assistant.message_delta' && d.deltaContent) y.metin(d.deltaContent);
      if (j.type === 'assistant.reasoning_delta' && d.deltaContent) y.dusunce(d.deltaContent);
      if (j.type === 'session.error') y.uyari(d.message || d.errorType);
      if (j.type === 'result') { y.oturum(j.sessionId || ''); if (!j.exitCode) y.bitti(); }
    },
  },
};

const duz = (c) => (typeof c === 'string' ? c : (c || []).filter((x) => x.type === 'text').map((x) => x.text).join('\n'));
/** Sohbet başka bir modelle başladıysa yeni araca kısa geçmişi aktarır. */
function gecmis(mesajlar) {
  const l = mesajlar.slice(0, -1).filter((m) => ['user', 'assistant'].includes(m.role) && duz(m.content).trim()).slice(-12);
  return l.length ? `[Bu sohbetin önceki bölümü]\n${l.map((m) => `${m.role === 'user' ? 'Kullanıcı' : 'Sen'}: ${duz(m.content).slice(0, 3000)}`).join('\n\n')}\n\n[Yeni istek]\n` : '';
}

/**
 * Bir kullanıcı turunu yerel araçla yürütür.
 * @param baglam sohbetle saklanan nesne: { [saglayici]: {oturum, adet} }
 */
async function tur({ id, ajan, mesajlar, sinyal, baglam, klasor, program, model, ad }) {
  if (model && !MODEL.test(model)) throw new Error('Model adı geçersiz karakter içeriyor.');
  const p = PROGRAM[id], s = SURUCU[id], kopru = ajan.kopru;
  fs.mkdirSync(klasor, { recursive: true });
  const kayit = (baglam[id] ||= {});
  // Araya başka modelin yanıtları girdiyse eski oturum eksik kalır; yeni oturum açılır.
  if (kayit.oturum && kayit.adet !== mesajlar.length - 1) delete kayit.oturum;
  const istek = (kayit.oturum ? '' : gecmis(mesajlar)) + duz(mesajlar.at(-1).content);
  const kes = new AbortController(), iptal = () => kes.abort();
  sinyal.addEventListener('abort', iptal, { once: true });
  let sira = Promise.resolve(), cagriSayisi = 0;
  ajan.yerel = true;
  const araclar = [...ajan.araclar(), SKILL_ARACI];
  const sunucu = await mcpSunucu(araclar, (arac, args) => {
    if (arac === 'skill_araci') { arac = String(args.arac || ''); args = args.girdi || {}; }
    if (++cagriSayisi > ajan.ayarlar.v.enCokAdim * 3) throw new Error('Adım sınırına ulaşıldı. Sonucu özetleyip bitir.');
    y.blok();
    const is = sira.then(() => ajan.aracKos(arac, args, kes.signal));   // araçlar sırayla çalışır; onaylar üst üste binmez
    sira = is.catch(() => {});
    return is;
  });
  let sonMetin = '', oge = null, hata = '', uyari = '', bitti = false, stderr = '', kul = null, yarim = '';
  const y = {
    oturum: (o) => { if (/^[\w-]{1,128}$/.test(o)) kayit.oturum = o; },
    blok() { oge = null; },
    ekle(tip, t) { if (oge?.tip !== tip) { oge = { tip, metin: '' }; if (tip === 'ajan') sonMetin += sonMetin ? '\n\n' : ''; } oge.metin += t; if (tip === 'ajan') sonMetin += t; kopru.oge(oge); },
    metin: (t) => y.ekle('ajan', t), dusunce: (t) => y.ekle('dusunce', t),
    yoksa: (t) => { if (t && !sonMetin) y.metin(t); },
    kullanim: (k) => { kul = k; }, hata: (h) => { hata = String(h); }, uyari: (h) => { uyari = String(h); }, bitti: () => { bitti = true; },
  };
  let sil;
  try {
    const h = s.hazirla({ klasor, sunucu, model, oturum: kayit.oturum, sistem: ajan.sistem({ yerel: true }), adlar: araclar.map((x) => x.function.name) });
    sil = h.sil;
    const [k, v, o] = komutSatiri(program, h.argv);
    const kod = await new Promise((coz) => {
      const c = spawn(k, v, { cwd: klasor, windowsHide: true, detached: !WIN, env: { ...ORTAM(), ...h.env, EVREN_MCP: sunucu.belirtec }, ...o });
      const dur = () => durdur(c);
      kes.signal.addEventListener('abort', dur, { once: true });
      if (kes.signal.aborted) dur();
      c.stdout.setEncoding('utf8'); c.stderr.setEncoding('utf8');
      c.stdout.on('data', (d) => {
        const l = (yarim + d).split('\n'); yarim = l.pop();
        for (const x of l) { let j; try { j = JSON.parse(x); } catch { continue; } s.olay(j, y); }
      });
      c.stderr.on('data', (d) => { stderr = (stderr + d).slice(-4000); });
      c.on('error', (e) => { hata = e.message; coz(-1); });
      c.on('close', coz);
      c.stdin.on('error', () => {});
      c.stdin.end(s.girdi(istek));
    });
    if (yarim.trim()) try { s.olay(JSON.parse(yarim), y); } catch { /* yarım satır */ }
    if (sinyal.aborted) throw Object.assign(new Error('Durduruldu.'), { name: 'AbortError' });
    if (hata || !bitti) {
      delete kayit.oturum; bellek.delete(id);
      const a = hata || uyari || stderr.trim().split('\n').slice(-4).join('\n') || `Program ${kod} koduyla kapandı.`;
      throw new Error(`${ad}: ${a.slice(0, 600)}${/log ?in|auth|401|credential/i.test(a) ? `\nOturum kapanmış olabilir. Terminalde "${p.giris}" komutuyla giriş yapın.` : ''}`);
    }
  } finally {
    kes.abort(); sinyal.removeEventListener('abort', iptal);
    sunucu.kapat();
    if (sil) fs.rmSync(sil, { force: true });
    if (sonMetin.trim()) mesajlar.push({ role: 'assistant', content: sonMetin.trim() });
    kayit.adet = mesajlar.length;
  }
  return kul;
}

module.exports = { PROGRAM, bul, durum, tur, mcpSunucu, komutSatiri, gecmis };
