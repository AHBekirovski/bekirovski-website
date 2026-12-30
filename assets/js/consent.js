/* Einwilligungs-Banner Autohaus Bekirovski
   Lädt Google Analytics, Google Ads und Meta-Pixel erst nach Einwilligung.
   Scharf schalten: in site.json unter "consent" die IDs eintragen. */
{
  const C = window.BK_CONSENT || {}, KEY = 'bk_consent_v1';
  const aktiv = !!(C.ga4 || C.google_ads || C.meta_pixel);
  if (!aktiv && !C.vorschau) { document.querySelectorAll('.ck-open').forEach(a => a.remove()); }
  else {
    const lies = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch (e) { return null; } };
    const schreib = v => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch (e) {} };
    const box = document.createElement('div');
    box.className = 'cks'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Cookie-Einstellungen');
    box.innerHTML = `<div class="cks-in">
      <div class="cks-t"><b>Ihre Privatsphäre ist uns wichtig</b>
      <p>Wir nutzen notwendige Cookies, damit die Website funktioniert. Mit Ihrer Einwilligung nutzen wir zusätzlich Statistik-Dienste (Google Analytics), um die Website zu verbessern, und Marketing-Dienste (Meta-Pixel, Google Ads), um zu messen, welche Anzeigen funktionieren, und Ihnen passende Angebote zu zeigen. Dabei können Daten an Meta und Google, auch in die USA, übermittelt werden. Ihre Einwilligung können Sie jederzeit über „Cookie-Einstellungen“ unten auf der Seite widerrufen. <a href="datenschutz.html">Datenschutz</a> · <a href="impressum.html">Impressum</a></p>
      <div class="cks-k"><label><input type="checkbox" checked disabled> Notwendig</label><label><input type="checkbox" id="ck-s"> Statistik</label><label><input type="checkbox" id="ck-m"> Marketing</label></div></div>
      <div class="cks-b"><button type="button" class="btn g" id="ck-all">Alle zulassen</button><button type="button" class="btn s" id="ck-sel">Auswahl speichern</button><button type="button" class="btn s" id="ck-no">Nur notwendige</button></div></div>`;
    document.body.appendChild(box);
    const zeig = () => { const v = lies() || {}; box.querySelector('#ck-s').checked = !!v.s; box.querySelector('#ck-m').checked = !!v.m; box.classList.add('on'); };
    const lade = v => {
      if (v.s && C.ga4) gtag('config', C.ga4);
      if (window.gtag) gtag('consent', 'update', {analytics_storage: v.s ? 'granted' : 'denied', ad_storage: v.m ? 'granted' : 'denied', ad_user_data: v.m ? 'granted' : 'denied', ad_personalization: v.m ? 'granted' : 'denied'});
      if (v.m && C.google_ads) gtag('config', C.google_ads);
      if (v.m && C.meta_pixel && !window.fbq) {
        !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
        fbq('init', C.meta_pixel); fbq('track', 'PageView');
      }
    };
    if (C.ga4 || C.google_ads) {   // Google Consent Mode v2: Standard alles abgelehnt
      window.dataLayer = window.dataLayer || []; window.gtag = function () { dataLayer.push(arguments); };
      gtag('consent', 'default', {analytics_storage: 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied'});
      gtag('js', new Date());
      const s = document.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + (C.ga4 || C.google_ads); document.head.appendChild(s);
    }
    const fertig = v => { v.t = new Date().toISOString(); schreib(v); box.classList.remove('on'); if (aktiv) lade(v); };
    box.querySelector('#ck-all').onclick = () => fertig({s: true, m: true});
    box.querySelector('#ck-no').onclick = () => fertig({s: false, m: false});
    box.querySelector('#ck-sel').onclick = () => fertig({s: box.querySelector('#ck-s').checked, m: box.querySelector('#ck-m').checked});
    document.addEventListener('click', e => { if (e.target.closest('.ck-open')) { e.preventDefault(); zeig(); } });
    const v = lies(); if (v) { if (aktiv) lade(v); } else zeig();
  }
}
