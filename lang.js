// SR / EN (14 Dec, his ask). The title "Mural before Kural" stays the same in both.
// Language: ?lang=sr|en (remembered), else the remembered choice, else the phone's language (sr/hr/bs/... -> sr).
// Serbian text is the key: t('Gledaj mural') -> 'Watch the mural' in English. HTML elements with data-t are
// translated from their own Serbian content when the page has loaded.
// Pages load it as lang.js?v=...: change that ?v= when this file changes, or phones keep the old copy for
// up to 10 min (14 Dec: new pill text showed in Serbian on his EN phone).
(() => {
  const q = new URLSearchParams(location.search).get('lang');
  try { if (q === 'sr' || q === 'en') localStorage.setItem('zz-lang', q); } catch (e) {}
  let saved = null; try { saved = localStorage.getItem('zz-lang'); } catch (e) {}
  let L = q === 'sr' || q === 'en' ? q : saved || (/^(sr|hr|bs|sh|cnr|mk|sl)\b/i.test(navigator.language || '') ? 'sr' : 'en');
  window.LANG = L; document.documentElement.lang = L;
  const EN = {
    // main page
    'Ovaj mural je prekrečen. <b>Uperi kameru u zid</b> i vrati ga na mesto.': 'This mural was painted over. <b>Point your camera at the wall</b> and bring it back.',
    'Gledaj mural': 'Watch the mural',
    'Ogrebi zid': 'Scratch wall',   // 'Scratch the wall' broke into two lines on a 390 px phone
    'Ispod kreča i dalje živi.': 'Still alive under the paint.',
    'Telefon ga vraća na zid.': 'Your phone puts it back on the wall.',
    'Zid ga pamti. Sad ga vidiš i ti.': 'The wall remembers. Now you see it too.',
    'Prekrečen. Ne zaboravljen.': 'Painted over. Not forgotten.',
    'Uperi kameru u zid.': 'Point your camera at the wall.',
    'Zid pamti.': 'The wall remembers.',
    'Uperi kameru i vrati mural na zid.': 'Point your camera and bring the mural back.',
    'Uperi kameru<br>u zid': 'Point camera<br>at the wall',
    'Uperi kameru u zid…': 'Point your camera at the wall…',
    'Nisi u Novom Sadu?<br><b>Ogrebi fotografiju →</b>': 'Not in Novi Sad?<br><b>Scratch a photo →</b>',
    'Snimi': 'Record',
    'Sačuvaj': 'Save',
    'Snimi ponovo': 'Record again',
    'Na iPhone-u: „Sačuvaj” → „Save Video” da ode u galeriju.': 'On iPhone: “Save” → “Save Video” to keep it in your Photos.',
    'Učitavam zid…': 'Loading the wall…',
    'Pokrećem kameru…': 'Starting the camera…',
    'Kamera nije dozvoljena': 'Camera not allowed',
    // greb
    'Uperi kameru u zid i grebi prstom.': 'Point your camera at the wall and scratch with your finger.',
    'Učitavam…': 'Loading…',
    'Pokreni kameru': 'Start the camera',
    'Prevuci prstom po zidu<small>ogrebi boju i otkrij mural ispod</small>': 'Drag your finger over the wall<small>scratch off the paint, find the mural underneath</small>',
    'Okreči': 'Repaint',
    'Okreči zid ponovo': 'Repaint the wall',
    'Pravi zid je u Novom Sadu. Ovo je njegova fotografija.': 'The real wall is in Novi Sad. This is a photo of it.',
    // kuca
    'Remed · The Only Truth · 2009 · probaj od kuće': 'Remed · The Only Truth · 2009 · try it at home',
    'Skeniraj QR telefonom.': 'Scan the QR code with your phone.',
    'Pritisni <b>Gledaj mural</b>.': 'Tap <b>Watch the mural</b>.',
    'Uperi telefon u sliku zida levo, da cela stane u kadar.': 'Point your phone at the wall photo on the left, so all of it is in the frame.',
    'Otvori ovu stranicu na računaru ili tabletu i uperi telefon u sliku zida.': 'Open this page on a computer or tablet and point your phone at the wall photo.',
    'Pravi zid je u Novom Sadu. Ovde je njegova fotografija, pa telefon misli da stoji ispred zida.': 'The real wall is in Novi Sad. This is its photo, so your phone thinks it is standing in front of the wall.',
  };
  window.t = s => L === 'en' ? (EN[s] ?? s) : s;
  // switch in place, no reload (14 Dec: a reload flashed the loading screen). Pages re-draw their own
  // script-made texts on the 'langchange' event.
  window.setLang = l => { try { localStorage.setItem('zz-lang', l); } catch (e) {}
    L = l; window.LANG = l; document.documentElement.lang = l;
    const u = new URL(location.href); if (u.searchParams.has('lang')) { u.searchParams.delete('lang'); history.replaceState(null, '', u); }
    apply(); dispatchEvent(new Event('langchange')); };
  // <span class="lang"></span> anywhere -> "SR | EN" switch
  const apply = () => {
    document.querySelectorAll('[data-t]').forEach(el => { if (el.dataset.sr === undefined) el.dataset.sr = el.innerHTML.trim(); el.innerHTML = t(el.dataset.sr); });
    document.querySelectorAll('[data-t-aria]').forEach(el => el.setAttribute('aria-label', t(el.dataset.tAria)));
    document.querySelectorAll('.lang').forEach(el => {
      el.innerHTML = ['sr', 'en'].map(l => `<a href="#" data-l="${l}"${l === L ? ' class="on"' : ''}>${l.toUpperCase()}</a>`).join('<i>|</i>');
      el.onclick = e => { const a = e.target.closest('a'); if (!a) return; e.preventDefault(); if (a.dataset.l !== L) setLang(a.dataset.l); };
    });
  };
  window.applyLang = apply;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply); else apply();
})();
