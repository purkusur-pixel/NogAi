/**
 * __BASLIK__
 * NogAi Studio yazdı. Google Apps Script içinde "formuOlustur" işlevini bir kez çalıştırın.
 * Her çalıştırma YENİ bir form oluşturur.
 */
const FORM = __VERI__;

function formuOlustur() {
  const form = FormApp.create(FORM.baslik);
  if (FORM.aciklama) form.setDescription(FORM.aciklama);
  form.setIsQuiz(FORM.sinav);
  form.setProgressBar(FORM.ilerleme);
  form.setShuffleQuestions(FORM.karistir);
  form.setCollectEmail(FORM.eposta);
  form.setLimitOneResponsePerUser(FORM.tekYanit);
  form.setShowLinkToRespondAgain(!FORM.tekYanit);
  if (FORM.tesekkur) form.setConfirmationMessage(FORM.tesekkur);

  const bolumler = {}, yonlu = [];
  FORM.sorular.forEach(function (s, i) {
    try {
      const o = soruEkle(form, s);
      if (s.tur === 'bolum') bolumler[s.soru] = o;
      if (s.yonlendir) yonlu.push([o, s]);
    } catch (e) {
      throw new Error((i + 1) + '. soru eklenemedi (' + s.soru + '): ' + e.message);
    }
  });
  // Bölümler hazır olduktan sonra "yanıta göre bölüme git" ayarlanır.
  yonlu.forEach(function (x) {
    x[0].setChoices(x[1].secenekler.map(function (t) {
      const h = x[1].yonlendir[t];
      return x[0].createChoice(t, !h ? FormApp.PageNavigationType.CONTINUE : h === 'gonder' ? FormApp.PageNavigationType.SUBMIT : bolumler[h]);
    }));
  });

  let tablo = '';
  if (FORM.tablo) {
    const t = SpreadsheetApp.create(FORM.baslik + ' (Yanıtlar)');
    form.setDestination(FormApp.DestinationType.SPREADSHEET, t.getId());
    tablo = t.getUrl();
  }
  if (FORM.yayimla && !form.isPublished()) form.setPublished(true);

  Logger.log('BİTTİ. ' + FORM.sorular.length + ' öğe eklendi.');
  Logger.log('Düzenleme adresi: ' + form.getEditUrl());
  Logger.log((FORM.yayimla ? 'Paylaşılacak adres: ' : 'Form YAYIMLANMADI. Yayımlayınca geçerli olacak adres: ') + form.getPublishedUrl());
  if (tablo) Logger.log('Yanıt tablosu: ' + tablo);
}

function soruEkle(form, s) {
  let o;
  switch (s.tur) {
    case 'bolum': o = form.addPageBreakItem(); break;
    case 'aciklama': o = form.addSectionHeaderItem(); break;
    case 'kisa':
      o = form.addTextItem();
      if (s.bicim === 'eposta') o.setValidation(FormApp.createTextValidation().setHelpText('Geçerli bir e-posta yazın.').requireTextIsEmail().build());
      if (s.bicim === 'sayi') o.setValidation(FormApp.createTextValidation().setHelpText('Yalnızca sayı yazın.').requireNumber().build());
      break;
    case 'paragraf': o = form.addParagraphTextItem(); break;
    case 'olcek': o = form.addScaleItem().setBounds(s.alt, s.ust).setLabels(s.alt_etiket, s.ust_etiket); break;
    case 'yildiz': o = form.addRatingItem().setRatingScaleLevel(s.ust).setRatingIcon(FormApp.RatingIconType.STAR); break;
    case 'izgara': o = form.addGridItem().setRows(s.satirlar).setColumns(s.sutunlar); break;
    case 'onay_izgara': o = form.addCheckboxGridItem().setRows(s.satirlar).setColumns(s.sutunlar); break;
    case 'tarih': o = form.addDateItem(); break;
    case 'saat': o = form.addTimeItem(); break;
    case 'onay_kutusu': o = form.addCheckboxItem(); break;
    case 'acilir': o = form.addListItem(); break;
    default: o = form.addMultipleChoiceItem();
  }
  o.setTitle(s.soru);
  const ek = [s.yardim, s.tur === 'bolum' || s.tur === 'aciklama' ? s.aciklama : ''].filter(String).join('\n');
  if (ek) o.setHelpText(ek);
  if (s.tur === 'bolum' || s.tur === 'aciklama') return o;
  o.setRequired(s.zorunlu);

  if (s.secenekler) {
    const puanli = FORM.sinav && s.dogru.length > 0;
    o.setChoices(s.secenekler.map(function (t, i) { return puanli ? o.createChoice(t, s.dogru.indexOf(i) >= 0) : o.createChoice(t); }));
    if (s.diger) o.showOtherOption(true);
    if (puanli && s.aciklama) {
      const g = FormApp.createFeedback().setText(s.aciklama).build();
      o.setFeedbackForCorrect(g);
      o.setFeedbackForIncorrect(g);
    }
  }
  if (FORM.sinav && s.puan > 0 && o.setPoints) o.setPoints(s.puan);
  return o;
}
