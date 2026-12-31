'use strict';
// İşe göre model seçimi: sunucunun listelediği modellerden göreve en uygun olanı bulur.

const GOREV = {
  genel: { ad: 'Sohbet ve ajan', tur: 'sohbet', sira: [/deepseek-v[\d.]+-(flash|pro)/, /^glm/, /^mimo/, /^qwen.*(next|max)/, /gemma/, /^gpt-[5-9](\.\d+)?$/, /claude-sonnet/, /^gemini-[\d.]+-flash$/, /mistral-large-latest/, /^grok-[\d.]+$/, /gpt-oss-120b/, /qwen/, /llama.*70b/] },
  kod: { ad: 'Kod yazma', tur: 'sohbet', sira: [/^glm/, /coder/, /deepseek-v/, /^mimo/, /^qwen/, /^gpt-[5-9](\.\d+)?$/, /claude-sonnet/, /codestral|devstral/, /mistral-large-latest/, /gpt-oss-120b/] },
  metin: { ad: 'Özet, çeviri ve sınıflama', tur: 'sohbet', sira: [/^qwen.*flash/, /gemma/, /deepseek.*flash/, /mini(?!max)|nano|haiku|flash/, /mistral-small-latest/, /gpt-oss-20b/, /8b/] },
  gorsel: { ad: 'Görsel anlama', tur: 'gorsel', sira: [/-vl-|vision/, /^qwen/, /gemma/, /deepseek-v4\.1/, /^mimo/, /mistral-large-latest/] },
  ocr: { ad: 'Görselden yazı okuma (OCR)', tur: 'ocr', sira: [/dots-ocr/, /ocr/] },
  ses: { ad: 'Ses tanıma', tur: 'ses', sira: [/asr/, /whisper-large-v3-turbo/, /whisper|transcri/, /voxtral-mini-latest/, /voxtral/] },
  konusma: { ad: 'Seslendirme', tur: 'konusma', sira: [/voxcpm/, /tts/] },
  siralama: { ad: 'Belge sıralama', tur: 'siralama', sira: [/rerank/] },
};
/** Liste henüz alınmadıysa kullanılacak bilinen Evren modelleri. */
const EVREN = [['deepseek-v4.1-flash', 'chat', 1], ['glm-5.3', 'chat'], ['qwen3.8-flash-next', 'chat', 1], ['gemma-4-31b', 'chat', 1], ['qwen3-vl-30b', 'vision_chat', 1], ['dots-ocr', 'ocr'], ['deepseek-ocr-2', 'ocr'],
  ['qwen3-asr-1.7b', 'audio_transcription'], ['qwen3-embedding-8b', 'embedding'], ['qwen3-reranker-8b', 'rerank'], ['voxcpm2', 'tts']].map(([id, gorev, g]) => ({ id, gorev, gorsel: !!g }));

/** Sunucu görev bilgisi vermezse model adından çıkarılır. */
function tanimla(m) {
  const id = String(m.id || m.name || '').replace(/^models\//, ''), ad = id.toLowerCase(), g = String(m.task || m.gorev || '').toLowerCase();
  const kip = JSON.stringify(m.modalities || m.architecture?.input_modalities || m.input_modalities || '').toLowerCase();
  const tur = /^mistral-ocr/.test(ad) ? 'ocr' : /safeguard|prompt-guard|orpheus/.test(ad) ? 'diger' : /voxtral/.test(ad) ? (/tts/.test(ad) ? 'konusma' : /realtime/.test(ad) ? 'diger' : /mini/.test(ad) ? 'ses' : 'diger') : /ocr/.test(g + ad) ? 'ocr' : /tts|speech$/.test(g) || /tts|voxcpm/.test(ad) ? 'konusma' : /audio|transcri|speech/.test(g) || /asr|whisper|transcri/.test(ad) ? 'ses' : /embed/.test(g + ad) ? 'gomme' : /rerank/.test(g + ad) ? 'siralama'
    : /guard|moderation|image-gen|dall-e|gpt-image|imagen|realtime|^(auto|laya|clef)$/.test(ad) || (g && !/chat|text|generation/.test(g)) ? 'diger' : 'sohbet';
  return { id, tur, gorsel: tur === 'sohbet' && (!!m.gorsel || /vision/.test(g) || /image/.test(kip) || /-vl-|vision|gpt-[4-9]|gemini|claude|gemma-[34]/.test(ad)) };
}

/** Göreve uygun bilinen modeller, en uygun başta; hiçbiri bilinmiyorsa ilk uygun olan. */
function sirali(gorev, liste) {
  const t = GOREV[gorev], l = liste.map(tanimla).filter((m) => (t.tur === 'gorsel' ? m.gorsel : m.tur === t.tur)), out = [];
  for (const d of t.sira) { const u = l.filter((m) => d.test(m.id.toLowerCase()) && !out.includes(m.id)).sort((a, b) => b.id.localeCompare(a.id, 'en', { numeric: true })); if (u.length && !out.some((x) => d.test(x.toLowerCase()))) out.push(u[0].id); }
  return out.length ? out : l.slice(0, 1).map((m) => m.id);
}

/** Göreve en uygun model; elle seçilen ad önceliklidir. Bulunamazsa ''. */
function sec(gorev, liste, elle) {
  if (elle) return elle;
  const t = GOREV[gorev], l = liste.map(tanimla).filter((m) => (t.tur === 'gorsel' ? m.gorsel : m.tur === t.tur));
  for (const d of t.sira) { const u = l.filter((m) => d.test(m.id.toLowerCase())).sort((a, b) => b.id.localeCompare(a.id, 'en', { numeric: true })); if (u.length) return u[0].id; }
  return l[0]?.id || '';
}

module.exports = { sirali, GOREV, EVREN, tanimla, sec };
