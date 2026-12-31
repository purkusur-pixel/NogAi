'use strict';
// Ayarlar > Görsel modeli sayfasının internet tarafı. Servisler, fiyatlar ve harcama sınırı gorsel-video-uret skill'inden gelir.
const vscode = require('vscode');
const fs = require('fs');
const path = require('path');

const SKILL = 'gorsel-video-uret', HF = 'hf-gorsel', EN_COK = 20;
const usd = (x) => x.toFixed(x < 0.01 ? 4 : x < 0.1 ? 3 : 2).replace('.', ',');
const MIME = { '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp' };

function skill(o) {
  const s = o.skiller.etkinler().find((x) => x.id === SKILL);
  if (!s) throw new Error("API ile üretim için “Görsel bul, değiştir, görsel ve video üret” skill'i açık olmalı. Ayarlar > Skill'ler bölümünden açın.");
  return s;
}

const EN_COK_GORSEL = 40;
/** İstenen ölçü için servise gidecek oran veya ölçü, bir de kırpılınca görünmeyecek pay. */
function olcuPlani(m, en, boy) {
  let w, h, oran = '';
  if (m.olcu) {
    // Servis serbest ölçü alıyorsa aynı oranda, modelin iyi çalıştığı alanda çizdirilir.
    const [az, cok, kat] = m.olcu, alan = en * boy, k = Math.min(Math.sqrt(Math.min(1.5e6, Math.max(6e5, alan)) / alan), cok / Math.max(en, boy)), kenar = (v) => Math.round(Math.min(cok, Math.max(az, v * k)) / kat) * kat;
    [w, h] = [kenar(en), kenar(boy)]; oran = `${w}x${h}`;
  } else if (m.oranlar.length) {
    const uzak = (o) => { const [a, b] = o.split(':'); return Math.abs(Math.log((a / b) / (en / boy))); };
    oran = m.oranlar.reduce((x, y) => (uzak(y) < uzak(x) ? y : x)); [w, h] = oran.split(':').map(Number);
  } else return { oran, kayip: null };
  const r = (w / h) / (en / boy);
  return { oran, kayip: 1 - Math.min(r, 1 / r) };
}
/** Ölçü kutusunun altında görünen açıklama. */
function olcuYazisi(m, en, boy, tam) {
  const p = olcuPlani(m, en, boy), cizim = p.oran ? `Servis ${p.oran.replace('x', '×')} ${m.olcu ? 'ölçüsünde' : 'oranında'} çizer` : 'Görselin ilk boyutunu model belirler', son = `dosya tam ${en}×${boy} kaydedilir`;
  if (p.kayip !== null && p.kayip < 0.02) return `${cizim}, ${son}.`;
  if (tam) return `${cizim}, ${son}. Görselin tamamı görünür, boş kalan yer arka planla doldurulur.`;
  return `${cizim}, ${son}. ${p.kayip === null ? 'Oran tutmazsa kenarlar kesilir.' : `Oran farkı için kenarlardan yaklaşık %${Math.round(p.kayip * 100)} kesilir.`}`;
}
const olcuOku = (v) => {
  if (!v.olcu) return null;
  const [en, boy] = [v.olcu.en, v.olcu.boy].map((x) => Math.round(Number(x)));
  if (![en, boy].every((x) => x >= 16 && x <= 8192)) throw new Error('En ve boy 16 ile 8192 piksel arasında olmalı.');
  return { en, boy, tam: !!v.olcu.tam };
};

/** Bir kare görselin yaklaşık fiyatı; kesin tutar üretmeden önce onay kartında gösterilir. */
function fiyat(m) {
  if (m.ucret_yazisi) return 'API ücreti yok, plan sınırınızdan düşer';
  if (m.karo) return `yaklaşık ${usd(m.karo.cikti * 4 * (m.adim || 1))} USD`;
  if (m.kaliteler) return `yaklaşık ${usd(m.fiyat.orta[0])} USD`;
  return m.fiyat ? `yaklaşık ${usd(m.fiyat[m.boylar[0]])} USD` : 'fiyatı önceden bilinmez';
}

/** Servisler, görsel modelleri ve hangi anahtarların girilmiş olduğu. Anahtarın kendisi sayfaya gitmez. */
async function durum(o) {
  const s = skill(o), t = JSON.parse(fs.readFileSync(path.join(s.klasor, 'modeller.json'), 'utf8')), var_ = await o.skiller.ayarDegerleri(s);
  return Object.entries(t.servisler).map(([id, x]) => ({
    id, ad: x.ad, adres: x.anahtar_adresi,
    ayarlar: x.ayarlar.map((ad) => { const a = s.ayarlar.find((k) => k.ad === ad); return { ad, etiket: a?.etiket || ad, gizli: a?.gizli !== false, dolu: !!String(var_[ad] ?? '').trim() }; }),
    modeller: t.secenekler.filter((m) => m.servis === id && m.tur === 'gorsel').map((m) => ({ id: m.kimlik, ad: m.ad, oranlar: m.oranlar || [], boylar: m.boylar || [], kaliteler: m.kaliteler || [], girdi: m.girdi || 0, olcu: m.olcu || null, sure: m.sure, fiyat: fiyat(m), not: m.not || '', ucretYazisi: m.ucret_yazisi || '' })),
  })).filter((x) => x.modeller.length).map((x) => ({ ...x, hazir: x.ayarlar.every((a) => a.dolu), fiyatTarihi: t.fiyat_tarihi }));
}

async function iste(o, fonksiyon, args, sinyal, sure) {
  const y = await o.skiller.calistir(skill(o), { ad: fonksiyon, dosya: 'scripts/panel.py', fonksiyon }, args, { calismaKlasoru: o.kok(), ciktiKlasoru: o.ciktiKlasoru(), sinyal, sure, sinir: 1e6 });
  if (!y.ok) throw new Error(String(y.hata).replace(/^\w+(Error|Hatasi): /, '').replace(/ \(\w+\.py:\d+\)$/, ''));
  return JSON.parse(y.sonuc);
}

/** Teklif alır, ücreti kullanıcıya onaylatır ve üretir. Kullanıcı vazgeçerse null döner. */
function uret(o, v, { ilerle = () => {} } = {}) {
  return o.gorsel.tekIs('uret', async (sinyal) => {
    const s = skill(o), l = await durum(o), servis = l.find((x) => x.modeller.some((m) => m.id === v.model)), m = servis?.modeller.find((x) => x.id === v.model);
    if (!m) throw new Error('Bir servis seçin.');
    if (!servis.hazir) throw new Error(`${servis.ad} anahtarı girilmemiş.`);
    const hf = String(v.hfModel || '').trim();
    if (m.id === HF && !/^[\w.-]+\/[\w.-]+$/.test(hf)) throw new Error('Hugging Face modelinin adını sahip/model biçiminde yazın.');
    if (!v.dosyadan && !String(v.istem || '').trim()) throw new Error('Ne çizileceğini yazın.');
    const olcu = olcuOku(v), plan = olcu && olcuPlani(m, olcu.en, olcu.boy), adet = Math.min(EN_COK, Math.max(1, Math.round(Number(v.adet)) || 1));
    const eksik = await o.skiller.eksikler(s);
    if (eksik.length) {
      if (await vscode.window.showInformationMessage('Gerekli Python kütüphaneleri kurulsun mu?', { modal: true, detail: eksik.join('\n') }, 'Kur') !== 'Kur') return null;
      ilerle({ asama: 'Kütüphane kuruluyor' }); await o.skiller.kutuphaneKur(s, eksik, { sinyal });
    }
    ilerle({ asama: 'İstem ve ücret hazırlanıyor' });
    const istemler = await o.gorsel.istemler(v, sinyal), coklu = !!v.dosyadan || istemler.length > 1, kartlar = [];
    // Çok kırpılacaksa modele konuyu orta şeritte tutması söylenir.
    const ek = plan && !olcu.tam && plan.kayip > 0.25 ? `. Keep the whole subject small and fully inside the middle ${olcu.en / olcu.boy > 1 ? 'horizontal' : 'vertical'} strip of the image, with only background around it` : '';
    if (istemler.length > EN_COK) throw new Error(`Bu seçimle ${istemler.length} çeşit çıkıyor. İnternetteki serviste tek seferde en çok ${EN_COK} çeşit üretilir; listeyi kısaltın.`);
    if (istemler.length * adet > EN_COK_GORSEL) throw new Error(`Bu seçimle ${istemler.length * adet} görsel çıkıyor. İnternetteki serviste tek seferde en çok ${EN_COK_GORSEL} görsel üretilir; sayıyı veya çeşidi azaltın.`);
    // Servis bir işte en çok 4 görsel alır; fazlası ayrı işlere bölünür.
    const isler = istemler.flatMap((x, no) => Array.from({ length: Math.ceil(adet / 4) }, (_, i) => ({ ...x, no, adet: Math.min(4, adet - i * 4) }))), bolundu = isler.length > 1;
    for (const [i, x] of isler.entries()) {
      ilerle({ asama: 'İstem ve ücret hazırlanıyor', ...(bolundu ? { oran: i / isler.length } : {}) });
      const { tutar, sinir, ...kart } = await iste(o, 'teklif', { secenek: m.id === HF ? hf : m.id, istek: x.istem + ek, oran: m.id === HF ? '' : plan ? plan.oran : v.oran, boy: v.boy || '', kalite: v.kalite || '', adet: x.adet, girdi: v.girdi || '' }, sinyal, 300000);
      kartlar.push({ ...x, kart, tutar, sinir });
    }
    const k0 = kartlar[0].kart, tutar = kartlar.some((x) => x.tutar === null) ? null : kartlar.reduce((t, x) => t + x.tutar, 0);
    // Harcama sınırı çeşitlerin toplamına uygulanır; döngü sınırı aşmanın yolu olmaz.
    if (tutar !== null && tutar > kartlar[0].sinir + 1e-9) throw new Error(`Toplam yaklaşık ${usd(tutar)} USD, tek iş sınırınız olan ${usd(kartlar[0].sinir)} USD'yi aşıyor. Çeşidi azaltın veya sınırı Ayarlar > Skill'ler bölümünden değiştirin.`);
    const sonOlcu = olcu ? `\nDosya ölçüsü: ${olcu.en}×${olcu.boy}. ${olcuYazisi(m, olcu.en, olcu.boy, olcu.tam)}` : '';
    const kisa = (s) => (s.length > 160 ? s.slice(0, 160) + '…' : s);
    const onay = await vscode.window.showWarningMessage(coklu ? `${istemler.length} çeşit internetteki serviste üretilsin mi?` : 'Görsel internetteki serviste üretilsin mi?', { modal: true, detail: bolundu
      ? `Servis: ${k0.servis}${sonOlcu}\nToplam: ${istemler.length * adet} görsel${coklu ? ` (${istemler.length} çeşit, her birinden ${adet})` : ''}\nToplam ücret: ${m.ucretYazisi ? m.ucretYazisi : tutar === null ? `${kartlar.length} iş, her biri: ${k0.tahmini_ucret}` : `yaklaşık ${usd(tutar)} USD (vergi hariç)`}\nSüre: ${kartlar.length} kez ${k0.tahmini_sure}, sırayla\nGiden görsel: ${k0.girdi}\n${coklu ? `Giden istemler:\n${istemler.map((x, i) => `${i + 1}. ${x.ad}: ${kisa(x.istem)}`).join('\n')}${ek ? `\nHer birine eklenen:${ek.slice(1)}` : ''}` : `Giden istem: ${k0.istek}`}`
      : `Servis: ${k0.servis}${sonOlcu}\nÜcret: ${k0.tahmini_ucret}\nSüre: ${k0.tahmini_sure}\nGiden istem: ${k0.istek}\nGiden görsel: ${k0.girdi}` }, 'Üret');
    if (onay !== 'Üret' || sinyal.aborted) return null;
    const gorseller = [], uyarilar = []; let ust = 0;
    for (const [i, x] of kartlar.entries()) {
      ilerle({ asama: `${servis.ad} üretiyor${bolundu ? ` (${i + 1}/${kartlar.length})` : ''}`, ayrinti: x.kart.tahmini_sure, ...(bolundu ? { oran: i / kartlar.length } : {}), ...(coklu ? { cesit: { no: x.no + 1, toplam: istemler.length, ad: x.ad, istem: x.kart.istek } } : {}) });
      let r;
      try { r = await iste(o, 'uret', x.kart, sinyal, 1500000); } catch (e) {
        if (sinyal.aborted) throw new Error('Durduruldu. İstek servise ulaştıysa ücret çıkmış olabilir; servis panelinize bakın.');
        if (!bolundu) throw e;
        r = { dosyalar: [], hatalar: [e.message] };
      }
      const on = coklu ? `${x.ad}: ` : '';
      let dosyalar = r.dosyalar;
      if (olcu && dosyalar.length) {
        ilerle({ asama: `Ölçü ayarlanıyor: ${olcu.en}×${olcu.boy}` });
        // Ücreti ödenmiş görsel, ölçü ayarlanamazsa da gösterilir.
        try { dosyalar = (await iste(o, 'olcule', { dosyalar, ...olcu }, undefined, 300000)).dosyalar; } catch (e) { uyarilar.push(`${on}Görsel ${olcu.en}×${olcu.boy} ölçüsüne getirilemedi, servisin gönderdiği haliyle duruyor: ${e.message}`); }
      }
      for (const yol of dosyalar) { const g = { yol, ad: x.ad, ...(olcu && dosyalar !== r.dosyalar ? { en: olcu.en, boy: olcu.boy } : {}), resim: `data:${MIME[path.extname(yol).toLowerCase()] || 'image/png'};base64,${fs.readFileSync(yol).toString('base64')}` }; gorseller.push(g); if (bolundu) ilerle({ gorsel: g }); }
      uyarilar.push(...[...r.hatalar, r.belirsiz && 'Servisten yanıt alınamadı; ücret çıkmış olabilir. Yeniden denemeden önce servis panelinize bakın.', r.suruyor && `Üretim serviste sürüyor. Sohbete “${r.is_no} numaralı görseli al” yazın.`].filter(Boolean).map((y) => on + y));
      // Ücretli işte arka arkaya iki çeşit olmazsa kalanlar gönderilmez.
      if (r.dosyalar.length || r.suruyor) ust = 0; else if (++ust > 1 && i < kartlar.length - 1) { uyarilar.push(`Arka arkaya iki iş sonuç vermediği için kalan ${kartlar.length - 1 - i} iş gönderilmedi.`); break; }
    }
    const uyari = uyarilar.join(' ');
    if (!gorseller.length) throw new Error(uyari || 'Servis görsel döndürmedi.');
    return { gorseller, istem: coklu ? istemler.map((x) => `${x.ad}: ${x.istem}${ek}`).join('\n') : k0.istek, uyari };
  });
}

/** Ayar sayfası için: yazılan ölçüde ne olacağı. */
async function olcuBilgi(o, { model, en, boy, tam }) {
  const m = (await durum(o)).flatMap((x) => x.modeller).find((x) => x.id === model), x = m && olcuOku({ olcu: { en, boy, tam } });
  return x ? { yazi: olcuYazisi(m, x.en, x.boy, tam), kayip: olcuPlani(m, x.en, x.boy).kayip } : { yazi: '' };
}

module.exports = { SKILL, durum, uret, olcuBilgi, olcuPlani };
