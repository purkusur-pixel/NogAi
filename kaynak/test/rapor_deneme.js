'use strict';
// Uçtan uca deneme: gerçek ajan döngüsü ve gerçek tarayıcı, sahte rapor sitesi ve senaryolu model.
// EVREN_PYTHON=playwright kurulu python  xvfb-run -a node test/rapor_deneme.js
const assert = require('assert'), fs = require('fs'), http = require('http'), os = require('os'), path = require('path');
const { Ajan } = require('../extension/lib/ajan'), { Skiller } = require('../extension/lib/skill'), { Python } = require('../extension/lib/python'), llm = require('../extension/lib/llm');
const k = fs.mkdtempSync(path.join(os.tmpdir(), 'evren-r-')); process.env.XDG_DATA_HOME = path.join(k, 'veri');
const AD = ['A.1.1. Yönetim modeli', 'A.2.1. Misyon ve vizyon', 'B.1.1. Hizmet içi eğitim', 'C.1.1. Kalite güvencesi'], D = AD.map(() => ({ metin: '', duzey: '1' })), kayit = []; let gonderildi = false;
const sayfa = () => `<meta charset=utf8><title>Rapor</title><h1>Rapor</h1>${kayit.length ? '<div class=alert>Kaydedildi</div>' : ''}` + AD.map((a, i) => `<h3>${a}</h3><p>${'Ölçüt açıklaması. '.repeat(300)}</p><form method=post action="/k?i=${i}" onsubmit="this.metin.value=this.querySelector('iframe').contentDocument.body.innerHTML;return confirm('Kaydedilsin mi?')"><iframe srcdoc="<body contenteditable=true>${D[i].metin.replace(/&/g, '&amp;').replace(/"/g, '&quot;')}</body>"></iframe><input type=hidden name=metin><select name=duzey>${[1, 2, 3, 4, 5].map((n) => `<option ${D[i].duzey == n ? 'selected' : ''} value=${n}>${n}. seviye</option>`).join('')}</select><button>Kaydet</button></form>`).join('') + '<form method=post action="/gonder"><button>Raporu Gönder</button></form>';
const s = http.createServer(async (q, y) => {
  y.setHeader('content-type', 'text/html;charset=utf-8');
  if (q.method === 'POST') { let g = ''; for await (const b of q) g += b; if (q.url === '/gonder') gonderildi = true; else { const i = +q.url.slice(-1), p = new URLSearchParams(g); D[i] = { metin: p.get('metin'), duzey: p.get('duzey') }; kayit.push(i); } y.statusCode = 302; y.setHeader('location', '/rapor'); return y.end(); }
  if (q.url === '/rapor') return y.end(sayfa());
  if (q.url === '/robots.txt') { y.statusCode = 404; return y.end(); }
  y.end(`<title>Birim ${q.url}</title>${[0, 1, 2, 3].map((i) => `<a href="/b/${i}">${AD[i].slice(7)}</a> `).join('')}<p>${AD[+q.url.slice(-1)] || 'Ana'} hakkında bilgi.</p>`);
}).listen(0, '127.0.0.1', async () => {
  const kok = `http://127.0.0.1:${s.address().port}`, ayarlar = { v: { enCokAdim: 150, kip: 'hizli', sicaklik: 0, ciktiKlasoru: 'ciktilar', rag: { motor: 'kapali' }, ekip: {} }, skillAyar: () => ({}), baglanti: async () => ({ ad: 'x', model: 'y' }), skillBaglanti: async () => null, gorevBaglanti: async () => null };
  const python = new Python(ayarlar, k), skiller = new Skiller({ ayarlar, python, hazirKlasor: path.join(__dirname, '../extension/skills'), klasor: path.join(k, 's'), kutuphaneler: path.join(k, 'l') });
  skiller.eksikler = async () => []; skiller.etkinler = () => skiller.liste.filter((x) => x.id === 'tarayici');
  const onaylar = [], oge = [], cagri = (ad, a) => ({ role: 'assistant', content: '', tool_calls: [{ id: `c${Math.random()}`, type: 'function', function: { name: ad, arguments: JSON.stringify(a) } }] }), bos = { role: 'assistant', content: '' };
  const tk = (adimlar, url) => cagri('tarayici_kullan', { url, adimlar }), alanlar = { eylem: 'alanlar' };
  const senaryo = [cagri('skill_oku', { skill: 'tarayici' }), tk([{ eylem: 'oku' }, alanlar], `${kok}/rapor`), cagri('site_tara', { url: `${kok}/b/` }), bos, cagri('site_ara', { sorgular: AD }),
    ...AD.flatMap((a, i) => [tk([alanlar]), tk([{ eylem: 'doldur', secici: `cerceve=${i + 1} >> body`, deger: `Birimimizde ${a} yürütülür.\n\n[Kanıt](${kok}/b/${i})` }, { eylem: 'sec', secici: `form:nth-of-type(${i + 1}) select`, deger: '2' }, { eylem: 'tikla', secici: `form:nth-of-type(${i + 1}) button`, deger: 'onayla' }]), bos, cagri('dosya_oku', { yol: 'rapor-ilerleme.md' })]),
    cagri('rapor_doldur', { bolumler: [{ baslik: AD[0], alanlar: [{ alan: 'metin düzenleyici', deger: `Birimimizde toplu. [Kanıt](${kok}/b/0)` }] }], uzerine_yaz: true }), tk([{ eylem: 'tikla', secici: 'text=Raporu Gönder' }]), tk([{ eylem: 'tikla', secici: 'text=Raporu Gönder', kritik: true }]), tk([{ eylem: 'kapat' }]), { role: 'assistant', content: 'Bitti' }];
  fs.writeFileSync(path.join(k, 'rapor-ilerleme.md'), 'x');
  llm.akis = async () => senaryo.shift();
  const ajan = new Ajan({ ayarlar, skiller, python, rag: {}, kok: k, kopru: { oge: (o) => oge.push(o), onay: async (o) => { onaylar.push(o.onay); return { izin: !o.onay.baslik.includes('gönderme'), hep: o.onay.hep }; } } });
  const m = [{ role: 'user', content: 'raporu doldur' }]; await ajan.tur(m, new AbortController().signal);
  for (const x of m.filter((x) => x.role === 'tool')) if (/^Hata/.test(x.content)) console.log(x.content.slice(0, 300));
  assert.deepEqual(kayit, [0, 1, 2, 3, 0]); assert.ok(D[0].metin.includes('toplu')); D.forEach((d, i) => { assert.equal(d.duzey, '2'); assert.ok(d.metin.includes(`<a href="${kok}/b/${i}">Kanıt</a>`), d.metin); });
  assert.equal(gonderildi, false); assert.equal(m.at(-1).content, 'Bitti');
  assert.deepEqual(onaylar.map((o) => o.hep), [true, false]); console.log(onaylar.map((o) => o.baslik).join('\n')); console.log('rapor denemesi tamam');
  s.closeAllConnections(); s.close(); fs.rmSync(k, { recursive: true, force: true }); process.exit(0);
});
process.on('unhandledRejection', (e) => { console.error(e); process.exit(1); });
