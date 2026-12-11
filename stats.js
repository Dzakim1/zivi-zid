// Visit counter: GoatCounter (dashboard: https://dzakim.goatcounter.com). No cookies, nothing personal.
// Counts the page visit (QR scan vs. shared link) plus a few events: stat('gledaj-mural') etc.
// Every event is counted at most once per page load. Nothing is sent from localhost (GoatCounter skips it).
(() => {
  const ENDPOINT = 'https://dzakim.goatcounter.com/count';
  const q = new URLSearchParams(location.search);
  const page = location.pathname.includes('/greb') ? 'greb' : 'mural';
  // the printed QR code opens the page with ?qr; the internal "Ogrebi zid" button opens greb/?go
  const from = q.has('qr') ? 'qr' : q.has('kuca') ? 'kuca' : q.has('go') ? 'sa-pocetne' : 'link';   // ?kuca = QR on the kuca/ page (try at home)
  const sent = new Set(), queue = [];
  const send = (path, title, event) => {
    const gc = window.goatcounter;
    if (gc && gc.count) { gc.count({ path, title, event }); (window.__statLog = window.__statLog || []).push(path); }   // log: for tests
    else queue.push([path, title, event]);
  };
  window.stat = (name, title) => {
    const key = page + '/' + name;
    if (sent.has(key)) return;
    sent.add(key);
    send(key, title || name, true);
  };
  window.goatcounter = { no_onload: true };
  const s = document.createElement('script');
  s.async = true; s.src = 'https://gc.zgo.at/count.js'; s.dataset.goatcounter = ENDPOINT;
  s.onload = () => {
    send('/' + page + (from === 'link' ? '' : '?' + from), page === 'greb' ? 'Ogrebi zid' : 'Mural before Kural', false);
    while (queue.length) send(...queue.shift());
  };
  document.head.appendChild(s);
})();
