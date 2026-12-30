/* Formularversand Autohaus Bekirovski.
   Ist in site.json "formular" ein Ziel eingetragen, wird direkt gesendet (ohne Mailprogramm).
   Ohne Ziel: Fallback über das Mailprogramm des Kunden (mailto). */
window.bkSenden = function (betreff, text, el, felder) {
  const C = window.BK_FORM || {}, mail = C.email || 'bekirovski@bekirovski.de';
  const zeig = (t, ok) => { if (el) { el.textContent = t; el.className = (el.className.replace(/ ?bk-(ok|err)/g, '')) + (ok ? ' bk-ok' : ' bk-err'); } };
  if (!C.ziel) {
    location.href = 'mailto:' + mail + '?subject=' + encodeURIComponent(betreff) + '&body=' + encodeURIComponent(text);
    zeig('Danke. Ihr E-Mail-Programm öffnet sich mit Ihrer Anfrage. Bitte dort noch auf Senden tippen.', true);
    return Promise.resolve('mailto');
  }
  const daten = Object.assign({}, felder || {}, { subject: betreff, message: text, from_name: 'bekirovski.de', seite: location.pathname });
  if (C.schluessel) daten.access_key = C.schluessel;
  zeig('Wird gesendet …', true);
  return fetch(C.ziel, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(daten) })
    .then(r => { if (!r.ok) throw new Error(r.status); zeig('Vielen Dank. Ihre Anfrage ist bei uns angekommen. Wir melden uns persönlich bei Ihnen.', true); return 'ok'; })
    .catch(() => { zeig('Das hat leider nicht geklappt. Bitte rufen Sie uns an: 02133 930930, oder schreiben Sie an ' + mail + '.', false); return 'fehler'; });
};
