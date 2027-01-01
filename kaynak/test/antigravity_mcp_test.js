'use strict';
// Antigravity -> NogAi Studio Tam Kontrol MCP Köprüsü Uçtan Uca Testi
const assert = require('assert');
const crypto = require('crypto');
const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
const { spawn } = require('child_process');

const { Ayarlar } = require('../extension/lib/ayar');
const { Skiller } = require('../extension/lib/skill');
const { Python } = require('../extension/lib/python');
const { AntigravityKontrol } = require('../extension/lib/antigravity');

function stdioIstemciBaslat(sunucuBetik, envEk) {
  const c = spawn(process.execPath, [sunucuBetik], {
    env: { ...process.env, ELECTRON_RUN_AS_NODE: '1', ...envEk },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  const bekleyen = new Map();
  let sayac = 0, yarim = '';
  c.stdout.setEncoding('utf8');
  c.stderr.setEncoding('utf8');
  c.stdout.on('data', (parca) => {
    const satirlar = (yarim + parca).split('\n');
    yarim = satirlar.pop();
    for (const s of satirlar) {
      if (!s.trim()) continue;
      const j = JSON.parse(s);
      if (j.id !== undefined && bekleyen.has(j.id)) {
        const coz = bekleyen.get(j.id);
        bekleyen.delete(j.id);
        coz(j);
      }
    }
  });
  const iste = (method, params = {}) => new Promise((coz) => {
    const id = ++sayac;
    bekleyen.set(id, coz);
    c.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n');
  });
  const cagir = async (name, args = {}) => {
    const y = await iste('tools/call', { name, arguments: args });
    assert(!y.error, JSON.stringify(y.error));
    const metin = y.result.content[0].text;
    assert(!y.result.isError, `MCP Hatası (${name}): ${metin}`);
    try { return JSON.parse(metin); } catch { return metin; }
  };
  const kapat = async () => {
    c.stdin.end();
    await new Promise((r) => c.on('close', r));
  };
  return { iste, cagir, kapat };
}

(async () => {
  const gecici = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'nogai-ag-test-')));
  const depo = path.join(gecici, 'depo');
  const proje = path.join(gecici, 'proje');
  fs.mkdirSync(depo, { recursive: true });
  fs.mkdirSync(proje, { recursive: true });
  fs.writeFileSync(path.join(proje, 'merhaba.txt'), 'NogAi test satırı 1\nNogAi test satırı 2\n', 'utf8');

  const kasa = new Map();
  const ayarlar = new Ayarlar(depo, {
    get: async (k) => kasa.get(k),
    store: async (k, v) => kasa.set(k, v),
    delete: async (k) => kasa.delete(k),
  });
  if (process.env.NOGAI_TEST_PYTHON) ayarlar.v.python = process.env.NOGAI_TEST_PYTHON;
  const python = new Python(ayarlar, gecici);
  const skiller = new Skiller({
    ayarlar,
    python,
    hazirKlasor: path.join(__dirname, '../extension/skills'),
    klasor: path.join(depo, 'skills'),
    kutuphaneler: path.join(gecici, 'kutuphaneler'),
  });

  // Sahte LLM sunucusu (nogai_sohbet_gonder ve baglanti_dene için)
  const sahteLlm = http.createServer(async (q, y) => {
    let g = '';
    for await (const b of q) g += b;
    y.setHeader('Content-Type', 'application/json');
    if (q.url.endsWith('/models')) {
      return y.end(JSON.stringify({ data: [{ id: 'test-model-1' }, { id: 'test-model-2' }] }));
    }
    const istek = JSON.parse(g || '{}');
    if (istek.stream) {
      y.setHeader('Content-Type', 'text/event-stream');
      y.write(`data: ${JSON.stringify({ choices: [{ delta: { content: 'Antigravity üzerinden ' }, finish_reason: null }] })}\n\n`);
      y.end(`data: ${JSON.stringify({ choices: [{ delta: { content: 'tam kontrol başarılı!' }, finish_reason: 'stop' }], usage: { prompt_tokens: 12, completion_tokens: 6 } })}\n\ndata: [DONE]\n\n`);
      return;
    }
    y.end(JSON.stringify({ choices: [{ message: { content: 'hazır' } }], usage: { prompt_tokens: 5, completion_tokens: 2 } }));
  });
  await new Promise((r) => sahteLlm.listen(0, '127.0.0.1', r));
  const sahteId = ayarlar.saglayiciEkle('SahteSunucu', `http://127.0.0.1:${sahteLlm.address().port}/v1`);
  await ayarlar.anahtarYaz(sahteId, 'test-anahtar');
  ayarlar.saglayiciKaydet(sahteId, { model: 'test-model-1', modeller: ['test-model-1'] });

  // Hafif Sohbet öykünücüsü
  const sohbetKlasor = path.join(depo, 'sohbetler');
  fs.mkdirSync(sohbetKlasor, { recursive: true });
  const sohbet = {
    turbo: false,
    kesici: null,
    kuyruk: [],
    onaylar: new Map(),
    farkVerisi: new Map(),
    bakilan: null,
    ozet: null,
    s: { id: crypto.randomUUID(), baslik: 'İlk Sohbet', zaman: Date.now(), kok: proje, mesajlar: [], ogeler: [], plan: [] },
    dosya: (id) => path.join(sohbetKlasor, `${id}.json`),
    bos() { this.s = { id: crypto.randomUUID(), baslik: '', zaman: Date.now(), kok: proje, mesajlar: [], ogeler: [], plan: [] }; },
    yeni() { this.bos(); },
    yoneticiAc() {},
    gonder() {},
    durumGonder: async () => {},
    projeListe: () => [{ kok: proje, ad: path.basename(proje), acik: true }],
    liste() {
      this.ozet = fs.readdirSync(sohbetKlasor).filter((f) => f.endsWith('.json')).map((f) => {
        const j = JSON.parse(fs.readFileSync(path.join(sohbetKlasor, f), 'utf8'));
        return { id: j.id, baslik: j.baslik, zaman: j.zaman, kok: j.kok, ara: JSON.stringify(j.ogeler || '').toLowerCase() };
      });
      return this.ozet;
    },
    markdown: (s) => `# ${s.baslik}\n\n` + (s.ogeler || []).map((o) => o.metin || '').join('\n\n'),
    async mesaj(m) {
      if (m.t === 'durdur') { this.kesici?.abort(); this.kesici = null; }
      if (m.t === 'onay') { const o = this.onaylar.get(m.id); this.onaylar.delete(m.id); o?.coz(m); }
      if (m.t === 'ac') { this.s = JSON.parse(fs.readFileSync(this.dosya(m.id), 'utf8')); }
    },
    async al(metin) {
      this.kesici = new AbortController();
      try {
        if (!this.s.baslik) this.s.baslik = metin.slice(0, 40);
        this.s.ogeler.push({ tip: 'kullanici', metin });
        this.s.mesajlar.push({ role: 'user', content: metin });
        const b = await ayarlar.baglanti();
        const llmMod = require('../extension/lib/llm');
        let yanit = '';
        await llmMod.akis(b, { mesajlar: this.s.mesajlar, araclar: [], sicaklik: 0, sinyal: this.kesici.signal }, (d) => {
          if (d.metin) yanit += d.metin;
        });
        this.s.ogeler.push({ tip: 'ajan', metin: yanit });
        this.s.mesajlar.push({ role: 'assistant', content: yanit });
        fs.writeFileSync(this.dosya(this.s.id), JSON.stringify(this.s), 'utf8');
      } finally {
        this.kesici = null;
      }
    },
  };

  const o = {
    context: { extension: { packageJSON: { version: '1.20.2' } }, extensionPath: path.join(__dirname, '../extension') },
    depo,
    ayarlar,
    python,
    skiller,
    sohbet,
    rag: { motor: 'basit' },
    kok: () => proje,
    ciktiKlasoru: () => path.join(proje, 'ciktilar'),
  };

  const sunucuBetik = path.join(__dirname, '../extension/antigravity/index.js');
  const baglantiYolu = path.join(depo, 'antigravity-mcp.json');

  // 1. ÇEVRİMDIŞI KİP TESTİ (Canlı sunucu başlamadan önce)
  const istemci = stdioIstemciBaslat(sunucuBetik, { NOGAI_DEPO: depo, NOGAI_BAGLANTI: baglantiYolu });
  const init = await istemci.iste('initialize', { protocolVersion: '2025-06-18' });
  assert.equal(init.result.serverInfo.name, 'nogai-kontrol');
  const aracListesi = (await istemci.iste('tools/list')).result.tools;
  assert.equal(aracListesi.length, 14);

  const cevrimdisiDurum = await istemci.cagir('nogai_durum', { ayrinti: true });
  assert.equal(cevrimdisiDurum.bagli, false);
  assert.equal(cevrimdisiDurum.kip, 'cevrimdisi');

  const cevrimdisiSkill = await istemci.cagir('nogai_skill_yonet', { eylem: 'listele' });
  assert(cevrimdisiSkill.toplam >= 50, `Beklenen >=50 skill, bulunan: ${cevrimdisiSkill.toplam}`);
  console.log('[1/4] Çevrimdışı MCP kontrolü tamam:', cevrimdisiSkill.toplam, 'skill okundu');

  // 2. CANLI KÖPRÜ BAŞLATMA & TAM KONTROL TESTİ
  const kontrol = new AntigravityKontrol(o, { dosya: baglantiYolu, oturumDosya: path.join(depo, 'antigravity-oturumlar.json') });
  o.antigravity = kontrol;
  await kontrol.baslat();
  assert(fs.existsSync(baglantiYolu));

  const canliDurum = await istemci.cagir('nogai_durum', { ayrinti: true });
  assert.equal(canliDurum.bagli, true);
  assert.equal(canliDurum.kip, 'canli');
  assert.equal(canliDurum.surum, '1.20.2');

  // Dosya okuma/yazma yerleşik ajan aracı
  const okunan = await istemci.cagir('nogai_arac_calistir', { arac: 'dosya_oku', girdi: { yol: 'merhaba.txt' } });
  assert.match(String(okunan), /NogAi test satırı 1/);

  await istemci.cagir('nogai_arac_calistir', { arac: 'dosya_yaz', girdi: { yol: 'uretilen.txt', icerik: 'MCP ile yazıldı!', neden: 'test' } });
  assert.equal(fs.readFileSync(path.join(proje, 'uretilen.txt'), 'utf8'), 'MCP ile yazıldı!');

  // Turbo ve onay yönetimi
  const turboAc = await istemci.cagir('nogai_onay_yonet', { eylem: 'turbo', acik: true });
  assert.equal(turboAc.turbo, true);
  assert.equal(sohbet.turbo, true);

  // Sohbet mesajı gönderme ve okuma
  const gonderilen = await istemci.cagir('nogai_sohbet_gonder', { metin: 'Test mesajı gönder', yeni_sohbet: true, bekle: true });
  assert.equal(gonderilen.durum, 'tamamlandi');
  assert.equal(gonderilen.yanit, 'Antigravity üzerinden tam kontrol başarılı!');

  const sohbetOkunan = await istemci.cagir('nogai_sohbet_oku', { id: gonderilen.sohbet_id });
  assert.equal(sohbetOkunan.ogeler.length, 2);

  // Proje hafızası (NOGAI.md) yazma & okuma
  await istemci.cagir('nogai_proje_yonet', { eylem: 'hafiza_yaz', icerik: '# Test Hafızası\n- Türkçe konuş\n' });
  await istemci.cagir('nogai_proje_yonet', { eylem: 'hafiza_yaz', icerik: 'APA 7 kullan', ekle: true });
  const hafiza = await istemci.cagir('nogai_proje_yonet', { eylem: 'hafiza_oku' });
  assert.match(hafiza.icerik, /APA 7 kullan/);
  console.log('[2/4] Canlı sohbet, araç, Turbo ve proje kontrolü tamam');

  // 3. PYTHON KODUNDAN YENİ SKILL OLUŞTURMA VE ÇALIŞTIRMA
  const yeniSkill = await istemci.cagir('nogai_skill_yonet', {
    eylem: 'olustur',
    id: 'hesap-makinesi',
    baslik: 'Hesap Makinesi',
    aciklama: 'İki sayıyı çarpan test skill aracı.',
    kod: 'def carp_hesapla(a: int, b: int) -> str:\n    """İki tam sayıyı çarpar."""\n    return f"Sonuc={a * b}"\n',
  });
  assert.equal(yeniSkill.id, 'hesap-makinesi');
  assert(yeniSkill.araclar.includes('carp_hesapla'));

  const skillSonuc = await istemci.cagir('nogai_arac_calistir', { arac: 'carp_hesapla', girdi: { a: 7, b: 8 } });
  assert.match(String(skillSonuc), /Sonuc=56/);
  console.log('[3/4] Python kodundan canlı skill üretimi ve çalıştırılması tamam:', skillSonuc);

  // 4. CANLI JAVASCRIPT KOD ÇALIŞTIRMA (nogai_kod_calistir)
  const kodSonuc = await istemci.cagir('nogai_kod_calistir', {
    tur: 'js',
    kod: 'return { klasor: o.kok(), turbo: sohbet.turbo, toplamSkill: skiller.liste.length, p: parametreler.x * 3 };',
    parametreler: { x: 14 },
  });
  assert.equal(kodSonuc.tamam, true);
  assert.equal(kodSonuc.sonuc.p, 42);
  assert.equal(kodSonuc.sonuc.turbo, true);
  console.log('[4/4] Canlı JS kod kontrolü (nogai_kod_calistir) tamam:', JSON.stringify(kodSonuc.sonuc));

  kontrol.durdur();
  assert(!fs.existsSync(baglantiYolu), 'Durdurulunca bağlantı dosyası temizlenmeli');
  await istemci.kapat();
  sahteLlm.close();
  fs.rmSync(gecici, { recursive: true, force: true });
  console.log('TÜM ANTIGRAVITY MCP TESTLERİ BAŞARIYLA GEÇTİ!');
})().catch((e) => {
  console.error('TEST HATASI:', e);
  process.exit(1);
});
