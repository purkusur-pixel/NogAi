'use strict';
// "Model ekle" sayfası: Hugging Face'te arama ve Ollama ile bilgisayarda çalışan modeller.

const HF = 'https://huggingface.co', KIMLIK = /^[\w.-]{1,96}\/[\w.-]{1,96}$/;
/** Arama türü -> Hugging Face görev etiketi ve uygulamadaki görev. */
const TUR = {
  sohbet: { ad: 'Sohbet ve yazı', etiket: 'text-generation', task: 'chat' },
  gorsel: { ad: 'Görsel anlama', etiket: 'image-text-to-text', task: 'chat', modalities: ['text', 'image'] },
  ses: { ad: 'Ses tanıma', etiket: 'automatic-speech-recognition', task: 'audio_transcription' },
};

async function getir(adres, sinyal = AbortSignal.timeout(20000)) {
  let y;
  try { y = await fetch(adres, { signal: sinyal, headers: { Accept: 'application/json' } }); } catch (e) { throw new Error(`Hugging Face'e ulaşılamadı. (${e.cause?.code || e.message})`); }
  if (!y.ok) throw Object.assign(new Error(y.status === 404 ? 'Model bulunamadı.' : y.status === 429 ? 'Hugging Face istek sınırına ulaşıldı. Biraz sonra deneyin.' : `Hugging Face ${y.status} döndürdü.`), { durum: y.status });
  return y.json();
}

/** gguf: bilgisayara indirilebilen; değilse internetten çalışan modeller. Anahtar gönderilmez. */
async function ara({ sorgu = '', tur = 'sohbet', gguf = false }) {
  const t = TUR[tur] || TUR.sohbet, q = new URLSearchParams({ sort: 'downloads', direction: '-1', limit: '20' });
  if (String(sorgu).trim()) q.set('search', String(sorgu).trim().slice(0, 100));
  if (gguf) q.set('filter', 'gguf'); else { q.set('pipeline_tag', t.etiket); q.set('inference_provider', 'all'); }
  const alan = ['downloads', 'likes', 'tags', 'gated', 'pipeline_tag'].map((a) => `&expand[]=${a}`).join('');
  let l;
  try { l = await getir(`${HF}/api/models?${q}${alan}`); } catch (e) { if (e.durum !== 400) throw e; l = await getir(`${HF}/api/models?${q}`); }
  return (Array.isArray(l) ? l : []).filter((m) => KIMLIK.test(m.id || '') && !(m.tags || []).includes('not-for-all-audiences')).map((m) => ({
    id: m.id, indirme: Number(m.downloads) || 0, begeni: Number(m.likes) || 0, izinli: !!m.gated, lisans: String((m.tags || []).find((x) => String(x).startsWith('license:')) || '').slice(8), tur,
  }));
}

/** Depodaki indirilebilir GGUF dosyaları, küçükten büyüğe. */
async function dosyalar(id) {
  if (!KIMLIK.test(id)) throw new Error('Model adını kullanici/depo biçiminde yazın.');
  const l = await getir(`${HF}/api/models/${id}/tree/main`);
  return l.filter((f) => f.type === 'file' && /^[\w.-]+\.gguf$/i.test(f.path) && !/mmproj|-of-\d+/i.test(f.path)).map((f) => ({ ad: f.path, boyut: Number(f.lfs?.size || f.size) || 0 })).sort((a, b) => a.boyut - b.boyut);
}

// ---------------------------------------------------------------- Ollama
const kok = (baseUrl) => new URL(baseUrl || 'http://localhost:11434').origin;
const AD = /^[\w./:-]{1,250}$/;

async function yerelIste(baseUrl, yol, { govde, yontem, sinyal } = {}) {
  let y;
  try { y = await fetch(kok(baseUrl) + yol, { method: yontem || (govde ? 'POST' : 'GET'), headers: { 'Content-Type': 'application/json' }, body: govde && JSON.stringify(govde), signal: sinyal || AbortSignal.timeout(15000) }); } catch (e) {
    if (sinyal?.aborted) throw new Error('Durduruldu.');
    throw Object.assign(new Error('Ollama çalışmıyor veya kurulu değil.'), { kapali: true });
  }
  if (!y.ok) { const t = await y.text(); let m = t; try { m = JSON.parse(t).error || t; } catch { /* düz metin */ } throw new Error(`Ollama: ${String(m).slice(0, 300)}`); }
  return y;
}

async function yereller(baseUrl) {
  try {
    const v = await (await yerelIste(baseUrl, '/api/tags', { sinyal: AbortSignal.timeout(3000) })).json();
    return { calisiyor: true, l: (v.models || []).map((m) => ({ ad: String(m.name || m.model), boyut: m.size || 0, bilgi: [m.details?.parameter_size, m.details?.quantization_level].filter(Boolean).join(', ') })) };
  } catch (e) { if (!e.kapali) throw e; return { calisiyor: false, l: [] }; }
}

/** Satır satır JSON akışını okur; hata satırı gelirse durur. */
async function akit(y, ilerleme, sinyal) {
  let tampon = '', son = '';
  const coz = new TextDecoder(), isle = (s) => {
    if (!s.trim()) return;
    const j = JSON.parse(s);
    if (j.error) throw new Error(`Ollama: ${j.error}`);
    son = j.status || son; ilerleme?.(j);
  };
  try {
    for await (const k of y.body) { tampon += coz.decode(k, { stream: true }); let n; while ((n = tampon.indexOf('\n')) >= 0) { const s = tampon.slice(0, n); tampon = tampon.slice(n + 1); isle(s); } }
    isle(tampon);
  } catch (e) { if (sinyal?.aborted) throw new Error('Durduruldu.'); throw e; }
  if (son !== 'success') throw new Error('İşlem yarıda kaldı. Yeniden denerseniz kaldığı yerden sürer.');
}

async function indir(baseUrl, ad, ilerleme, sinyal) {
  if (!AD.test(ad)) throw new Error('Model adı geçersiz.');
  await akit(await yerelIste(baseUrl, '/api/pull', { govde: { model: ad, stream: true }, sinyal }), ilerleme, sinyal);
}
async function sil(baseUrl, ad) { if (!AD.test(ad)) throw new Error('Model adı geçersiz.'); await yerelIste(baseUrl, '/api/delete', { govde: { model: ad }, yontem: 'DELETE' }); }
/** Ollama'nın kendi sunucularında çalışan modelleri: adı "cloud" ile biter, bilgisayara inmez. */
const bulutMu = (ad) => /[:-]cloud$/i.test(String(ad || ''));
/** Ajan için bağlamı uzatılmış kopyaların adı: qwen3:8b -> qwen3-evren16k:8b */
const HAZIR = /-evren\d+k(:|$)/;
const hazirAd = (ad, baglam) => { const [, govde, etiket = 'latest'] = /^(.*?)(?::([^:/]+))?$/.exec(String(ad).replace(HAZIR, '$1')); return `${govde.split('/').pop().toLowerCase()}-evren${Math.round(baglam / 1024)}k:${etiket}`; };

/** Modelin yetenekleri: araç kullanma, görsel anlama, ayarlı ve en çok bağlam. */
async function bilgi(baseUrl, ad) {
  const v = await (await yerelIste(baseUrl, '/api/show', { govde: { model: ad } })).json(), y = v.capabilities || [];
  const enCok = Object.entries(v.model_info || {}).find(([k]) => k.endsWith('.context_length'))?.[1];
  return { arac: y.includes('tools'), gorsel: y.includes('vision'), gomme: y.includes('embedding') && !y.includes('completion'), baglam: Number(/^num_ctx\s+(\d+)/m.exec(v.parameters || '')?.[1]) || 0, enCok: Number(enCok) || 0 };
}

/** Belleğe yüklü model ekran kartında mı çalışıyor? Bilinmiyorsa null. */
async function nerede(baseUrl, ad) {
  const v = await (await yerelIste(baseUrl, '/api/ps')).json(), m = (v.models || []).find((x) => [x.name, x.model].includes(ad) || x.name === `${ad}:latest`);
  return m?.size ? Math.round(((m.size_vram || 0) / m.size) * 100) : null;
}

/** Belleğe göre önerilen modeller (ollama.com, Aralık 2026). bellek: önerilen en az bilgisayar belleği, GB. */
const ONERI = [
  { ad: 'bonsai-2:4b', boyut: 1.6e9, bellek: 8, not: 'Eski veya ekran kartsız bilgisayar; basit işler' },
  { ad: 'bonsai-2:9b', boyut: 3.2e9, bellek: 12, not: 'Orta düzey bilgisayar' },
  { ad: 'mimo-v2.6:9b', boyut: 6.6e9, bellek: 16, not: '8 GB ve üzeri ekran kartı' },
  { ad: 'qwen3.8:27b', boyut: 19e9, bellek: 32, not: '24 GB ekran kartı' },
  { ad: 'qwen4:35b', boyut: 37e9, bellek: 64, not: 'İş istasyonu' },
];

/** Var olan modelden, uzun bağlamlı yeni bir ad; ağırlıklar yeniden indirilmez. */
async function turet(baseUrl, ad, kaynak, baglam) {
  if (!AD.test(ad) || !AD.test(kaynak)) throw new Error('Model adı geçersiz.');
  await akit(await yerelIste(baseUrl, '/api/create', { govde: { model: ad, from: kaynak, parameters: { num_ctx: baglam }, stream: true }, sinyal: AbortSignal.timeout(300000) }));
}

// OmniRoute'un API anahtarı istemeyen, çerez, sohbet aboneliği veya oturum kopyası kullanan yolları (kaynağındaki authType none/oauth/web kayıtları).
const GECIT_DISI = new Set(('agy aihorde aisenseapi antigravity auggie chatgpt claude cline clinepass codebuddy-cn codebuddy-intl codex combo cursor devin-cli devin-desktop ghe-copilot github gitlab-duo '
  + 'google-ai-ultra-hermes inf-code kilo-gateway kilocode kiro minimax-code mistral-vibe naga-ac openference qwenwork qwenwork-enterprise rosebud trae uc workbuddy zcode zed-hosted').split(' '));
/** Bu model yalnızca kullanıcının API anahtarıyla bağladığı bir sağlayıcıdan gelmiyorsa true. auto/* de böyledir: isteğin nereye gideceği belli olmaz. */
const gecitDisi = (m) => { const s = String(m.sahip || '').toLowerCase(); return !s || GECIT_DISI.has(s) || /^g4f-|-(web|playground|cli|agentic|app-server|translate)$/.test(s) || /^auto(\/|$)/.test(m.id); };

module.exports = { gecitDisi, nerede, ONERI, bulutMu, HAZIR, hazirAd, bilgi, TUR, KIMLIK, ara, dosyalar, yereller, indir, sil, turet };
