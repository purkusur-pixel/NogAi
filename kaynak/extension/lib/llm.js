'use strict';
// OpenAI uyumlu sohbet istemcisi (akışlı).

const crypto = require('crypto');
const http = require('http');
const { Readable } = require('stream');

const BURADA = /^http:\/\/(localhost|127(\.\d+){3}|\[::1\])([:/]|$)/;
/** Yerel model uzun girdiyi işlerken dakikalarca başlık göndermeyebilir; fetch beşinci dakikada keser. Bu istekte süre sınırı yoktur. */
const yerelFetch = (adres, { method, headers, body, signal }) => new Promise((coz, at) => {
  const q = http.request(adres, { method, headers, signal }, (y) => coz(new Response(Readable.toWeb(y), { status: y.statusCode, headers: Object.entries(y.headers).map(([k, v]) => [k, String(v)]) })));
  q.on('error', at); q.end(body);
});

class ApiHatasi extends Error {
  constructor(durum, govde, adres) {
    let ayrinti = govde;
    try { const j = JSON.parse(govde); ayrinti = j.error?.message || j.message || j.detail || govde; } catch { /* düz metin */ }
    if (typeof ayrinti !== 'string') ayrinti = JSON.stringify(ayrinti);
    const ipucu = /terms_not_accepted/.test(govde) ? 'Evren kullanım şartlarını henüz onaylamadınız. Ayarlar > Model ve API bölümünden okuyup onaylayın.'
      : durum === 401 ? 'API anahtarı kabul edilmedi. Ayarlar > Model ve API bölümünden kontrol edin.'
      : durum === 402 ? 'Hesap bakiyesi yetersiz.'
      : durum === 404 ? 'Model veya adres bulunamadı. Ayarlardan başka bir model seçin.'
      : durum === 429 ? 'İstek sınırına ulaşıldı. Biraz bekleyip yeniden deneyin.' : '';
    super([ipucu, `(${durum}) ${String(ayrinti).slice(0, 400)}`].filter(Boolean).join('\n'));
    this.durum = durum; this.sartlar = /terms_not_accepted/.test(govde);
  }
}

function basliklar(b) {
  const h = { 'Content-Type': 'application/json' };
  if (b.api_key) h.Authorization = 'Bearer ' + b.api_key;
  return h;
}

async function istek(b, yol, { govde, sinyal, yontem } = {}) {
  if (!/^https?:\/\//.test(b.base_url)) throw new Error('API adresi http:// veya https:// ile başlamalı.');
  let y;
  try {
    y = await (BURADA.test(b.base_url) && govde ? yerelFetch : fetch)(b.base_url + yol, {
      method: yontem || (govde ? 'POST' : 'GET'), headers: basliklar(b), body: govde && JSON.stringify(govde), signal: sinyal,
    });
  } catch (e) {
    if (e.name === 'AbortError') throw e;
    if (/^OmniRoute/.test(b.ad)) throw new Error(`OmniRoute'a ulaşılamadı. Terminalde omniroute yazıp başlatın, açık kalsın ve yeniden deneyin. (${e.cause?.code || e.code || e.message})`);
    if (BURADA.test(b.base_url)) throw new Error(`Bilgisayarınızdaki model programına ulaşılamadı. Ollama'yı (veya kullandığınız programı) açıp yeniden deneyin. (${e.cause?.code || e.code || e.message})`);
    throw new Error(`${new URL(b.base_url).host} adresine ulaşılamadı. (${e.cause?.code || e.message})`);
  }
  if (!y.ok) throw new ApiHatasi(y.status, await y.text());
  return y;
}

const json = async (b, yol, a) => (await istek(b, yol, a)).json();

const MODEL_TURU = { chat: 'chat', language: 'chat', code: 'chat', image: 'image', video: 'video', embedding: 'embedding', rerank: 'rerank', moderation: 'moderation', audio: 'tts', transcribe: 'audio_transcription' };
/** Sunucunun model listesi: [{id, task, modalities}] */
async function modeller(b) {
  const v = await json(b, '/models', { sinyal: AbortSignal.timeout(20000) });
  return (Array.isArray(v) ? v : v.data || v.models || []).map((m) => ({ ...(/^OmniRoute/.test(b.ad) && { sahip: m.owned_by }), id: String(m.id || m.name || '').replace(/^models\//, ''), task: m.task || MODEL_TURU[m.type], modalities: m.modalities || m.input_modalities || m.architecture?.input_modalities || (m.capabilities?.vision ? ['text', 'image'] : undefined) })).filter((m) => m.id);
}
const kullanimOku = (u) => { const o = u.prompt_tokens_details?.cached_tokens || u.prompt_cache_hit_tokens || 0; return { girdi: Math.max(0, (u.prompt_tokens || 0) - o), onbellek: o, cikti: u.completion_tokens || 0 }; };
// Yalnızca desteklediği bilinen sunuculara gönderilir; diğerleri bilinmeyen alanda hata verebilir.
const KULLANIM_VERIR = /^https:\/\/(api\.openai\.com|api\.deepseek\.com|openrouter\.ai|generativelanguage\.googleapis\.com|api\.anthropic\.com)\//;

/** Tek yanıt; araçsız. */
async function sor(b, mesajlar, { sicaklik = 0.2, sinyal, kullanim } = {}) {
  const v = await json(b, '/chat/completions', { govde: { model: b.model, messages: mesajlar, temperature: sicaklik }, sinyal });
  if (v.usage) kullanim?.(kullanimOku(v.usage));
  const c = v.choices?.[0]?.message?.content;
  return Array.isArray(c) ? c.map((x) => x.text || '').join('') : c || '';
}

// Bu sunucular başka modelden kalan alanları ve uzun araç kimliklerini reddeder.
const KATI = /^https:\/\/(api\.(groq|mistral|cerebras)\.(com|ai)|router\.huggingface\.co)\//;
const kisaKimlik = (id) => (/^[A-Za-z0-9]{9}$/.test(id) ? id : crypto.createHash('sha256').update(String(id)).digest('hex').slice(0, 9));
function uyarla(b, mesajlar) {
  if (!KATI.test(b.base_url + '/')) return mesajlar;
  const mis = /api\.mistral\.ai/.test(b.base_url), k = (id) => (mis ? kisaKimlik(id) : id);
  return mesajlar.map(({ reasoning_content: _, ...m }) => ({
    ...m, ...(m.tool_calls ? { tool_calls: m.tool_calls.map(({ extra_content: __, ...c }) => ({ ...c, id: k(c.id) })) } : {}), ...(m.tool_call_id ? { tool_call_id: k(m.tool_call_id) } : {}),
  }));
}

/** Uzak modelin takıldığını anlama süreleri (ms): ilk parça, iki parça arası sessizlik, yanıt vermeden yalnızca düşünme. Yerel modele uygulanmaz. */
const SURE = { ilk: 300000, sessiz: 150000, dusunce: 480000 };

/** Akışlı yanıt. parca({metin|dusunce}) ile canlı bildirir, sonunda asistan mesajını döndürür. */
async function akis(b, secenek, parca) {
  if (BURADA.test(b.base_url)) return akisOku(b, secenek, parca, () => {});
  const kes = new AbortController(), ust = secenek.sinyal;
  let saat, neden = '', isBas = Date.now();
  const kur = (ms, n) => { clearTimeout(saat); saat = setTimeout(() => { neden = n; kes.abort(); }, ms); };
  // tur: 'dusunce' veya 'is' (metin ya da araç çağrısı)
  const canli = (tur) => {
    if (tur === 'is') isBas = Date.now();
    const kalan = SURE.dusunce - (Date.now() - isBas);
    if (kalan < SURE.sessiz) kur(Math.max(0, kalan), 'dusunce'); else kur(SURE.sessiz, 'sessiz');
  };
  kur(SURE.ilk, 'sessiz');
  try { return await akisOku(b, { ...secenek, sinyal: ust ? AbortSignal.any([ust, kes.signal]) : kes.signal }, parca, canli); } catch (e) {
    if (!neden || ust?.aborted) throw e;
    throw Object.assign(new Error(neden === 'dusunce' ? 'Model çok uzun düşündü, yanıta geçmedi.' : 'Model yanıtı yarıda kaldı, uzun süre ses gelmedi.'), { takildi: neden });
  } finally { clearTimeout(saat); }
}

async function akisOku(b, { mesajlar, araclar, sicaklik, sinyal }, parca, canli) {
  const govde = { model: b.model, messages: uyarla(b, mesajlar), temperature: sicaklik, stream: true };
  if (KULLANIM_VERIR.test(b.base_url + '/')) govde.stream_options = { include_usage: true };
  if (araclar?.length) { govde.tools = araclar; govde.tool_choice = 'auto'; }
  const y = await istek(b, '/chat/completions', { govde, sinyal });
  const m = { role: 'assistant', content: '' };
  const cagri = [];
  const isle = (d) => {
    if (!d) return;
    if (d.tool_calls?.length || (typeof d.content === 'string' ? d.content : d.content?.some?.((x) => x.type !== 'thinking'))) canli('is');
    else if (d.reasoning_content || d.reasoning || d.content?.length) canli('dusunce');
    if (Array.isArray(d.content)) {   // Mistral düşünen modellerde içeriği parça listesi olarak verir
      const duz = (l) => (l || []).map((x) => (typeof x === 'string' ? x : x.text || '')).join('');
      const dus = d.content.filter((x) => x.type === 'thinking').map((x) => (typeof x.thinking === 'string' ? x.thinking : duz(x.thinking))).join('');
      if (dus) parca({ dusunce: dus });
      d = { ...d, content: duz(d.content.filter((x) => x.type !== 'thinking')) };
    }
    const dusunce = d.reasoning_content || d.reasoning;
    if (typeof dusunce === 'string' && dusunce) {
      if (d.reasoning_content) m.reasoning_content = (m.reasoning_content || '') + dusunce;
      parca({ dusunce });
    }
    if (typeof d.content === 'string' && d.content) { m.content += d.content; parca({ metin: d.content }); }
    for (const t of d.tool_calls || []) {
      // Bazı sunucular index göndermez; yeni bir id yeni çağrı demektir.
      let i = t.index ?? (t.id && !cagri.some((c) => c?.id === t.id) ? cagri.length : Math.max(0, cagri.length - 1));
      const c = (cagri[i] ??= { id: '', type: 'function', function: { name: '', arguments: '' } });
      if (t.id) c.id = t.id;
      if (t.extra_content) c.extra_content = t.extra_content;
      if (t.function?.name && !c.function.name) { c.function.name = t.function.name; parca({ arac: t.function.name }); }
      const a = t.function?.arguments;
      if (a) c.function.arguments += typeof a === 'string' ? a : JSON.stringify(a);
    }
  };
  let kul = null;
  if (!/event-stream/.test(y.headers.get('content-type') || '')) {
    const v = await y.json();
    isle(v.choices?.[0]?.message);
    if (v.usage) parca({ kullanim: kullanimOku(v.usage) });
  } else {
    let tampon = '';
    const coz = new TextDecoder();
    oku: for await (const k of y.body) {
      tampon += coz.decode(k, { stream: true });
      let n;
      while ((n = tampon.indexOf('\n')) >= 0) {
        const s = tampon.slice(0, n).trim();
        tampon = tampon.slice(n + 1);
        if (!s.startsWith('data:')) continue;
        const veri = s.slice(5).trim();
        if (veri === '[DONE]') break oku;
        let j;
        try { j = JSON.parse(veri); } catch { continue; }
        if (j.error) throw new ApiHatasi(j.error.code || 500, JSON.stringify(j));
        const u = j.usage || j.x_groq?.usage;
        if (u) kul = kullanimOku(u);
        isle(j.choices?.[0]?.delta);
        if (j.choices?.[0]?.finish_reason) parca({ bitis: j.choices[0].finish_reason });
      }
    }
    if (kul) parca({ kullanim: kul });
  }
  const dolu = cagri.filter((c) => c?.function.name);
  dolu.forEach((c, i) => { c.id ||= `cagri_${Date.now()}_${i}`; c.function.arguments ||= '{}'; });
  if (dolu.length) m.tool_calls = dolu;
  return m;
}

module.exports = { SURE, akis, sor, uyarla, modeller, json, ApiHatasi };
