/* The Clarity Protocol — cookie choice + Google Analytics 4 + Microsoft Clarity (UK GDPR / PECR).
   Google Analytics runs in consent mode: cookieless, anonymous pings until Accept; cookies only after Accept.
   Microsoft Clarity loads only after Accept. Decline removes their cookies.
   The choice is kept on this device only (localStorage key "tcp-consent" = "yes" / "no"), not in a cookie.
   IDs come from content/site.json → "analytics" (they are public by design, not secrets).
   Events (cookieless until Accept): amazon_click (format + placement), book_click, substack_click, outbound_click, form_sent (topic only),
   look_inside_page (page, mode, placement), look_inside_mode (mode, placement), reviews_scroll (direction), review_read_more (reviewer). */
(function () {
  var me = document.currentScript;
  var GA_ID = me && me.dataset.ga || '';
  var CLARITY_ID = me && me.dataset.clarity || '';
  if (!GA_ID && !CLARITY_ID) return;               // no trackers configured: no banner needed
  var KEY = 'tcp-consent';
  var ck = document.getElementById('cookie');
  var on = false;

  // Google consent mode (advanced): gtag loads on every visit with analytics cookies DENIED.
  // Until Accept, Google only gets anonymous cookieless pings (no _ga cookie, no ads features), which GA4 uses to model totals.
  // Accept turns analytics cookies on and loads Clarity. Clarity never loads without Accept.
  var gaReady = false;
  function initGA(granted) {
    if (!GA_ID || gaReady) return; gaReady = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    gtag('consent', 'default', { analytics_storage: granted ? 'granted' : 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
    gtag('js', new Date());
    gtag('config', GA_ID, { allow_google_signals: false, allow_ad_personalization_signals: false });
    var s = document.createElement('script');
    s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(GA_ID);
    document.head.appendChild(s);
  }
  function load() {
    if (on) return; on = true;
    if (GA_ID) { if (gaReady) gtag('consent', 'update', { analytics_storage: 'granted' }); else initGA(true); }
    if (CLARITY_ID) {
      window.clarity = window.clarity || function () { (window.clarity.q = window.clarity.q || []).push(arguments); };
      var c = document.createElement('script');
      c.async = true; c.src = 'https://www.clarity.ms/tag/' + encodeURIComponent(CLARITY_ID);
      document.head.appendChild(c);
      window.clarity('consent');
    }
  }
  function track(name, params) {
    if (window.gtag) gtag('event', name, Object.assign({ page: location.pathname }, params || {}));
  }

  var COOKIES = /^(_ga|_gid|_clck|_clsk|CLID|ANONCHK|MR|MUID|SM)/;
  function clearCookies() {
    var host = location.hostname, bare = host.replace(/^www\./, '');
    document.cookie.split(';').map(function (x) { return x.split('=')[0].trim(); }).filter(function (n) { return COOKIES.test(n); })
      .forEach(function (n) {
        ['', '; domain=' + host, '; domain=.' + host, '; domain=' + bare, '; domain=.' + bare].forEach(function (d) {
          document.cookie = n + '=; Max-Age=0; path=/' + d;
        });
      });
  }
  function choose(yes) {
    try { localStorage.setItem(KEY, yes ? 'yes' : 'no'); } catch (e) {}
    if (ck) ck.classList.remove('show');
    if (yes) load();
    else { if (gaReady) gtag('consent', 'update', { analytics_storage: 'denied' }); clearCookies(); if (on) location.reload(); }   // stop tools that were already running on this page
  }

  var saved = null; try { saved = localStorage.getItem(KEY); } catch (e) {}
  initGA(saved === 'yes');
  if (saved === 'yes') load();
  if (ck) {
    if (!saved) ck.classList.add('show');   // shown at once (the page also shows it inline), so it never paints late
    ck.addEventListener('click', function (ev) { var b = ev.target.closest('[data-c]'); if (b) choose(b.dataset.c === 'yes'); });
  }
  document.addEventListener('click', function (ev) {
    if (ev.target.closest('[data-cookie-settings]')) { ev.preventDefault(); if (ck) ck.classList.add('show'); }
  });

  // ---- events ----
  // Every click on a link or button is sent with: which format (hardcover / kindle / paperback),
  // where on the site it was (data-placement, or the section it sits in), and the page.
  function where(a) {
    if (a.dataset.placement) return a.dataset.placement;
    var sec = a.closest('section, footer, header');
    return sec ? (sec.tagName === 'SECTION' ? (sec.className.split(' ')[0] || 'section') : sec.tagName.toLowerCase()) : 'page';
  }
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest('a[href]'); if (!a) return;
    var url; try { url = new URL(a.href, location.href); } catch (e) { return; }
    var p = { link_text: (a.getAttribute('aria-label') || a.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60), placement: where(a) };
    if (/(^|\.)amazon\./i.test(url.hostname)) {
      p.format = a.dataset.format || (/B0H5WQ58DB/.test(url.pathname) ? 'kindle' : 'hardcover');
      track('amazon_click', p);
    } else if (/substack\.com$/i.test(url.hostname)) track('substack_click', p);
    else if (url.hostname !== location.hostname) { p.link_domain = url.hostname; track('outbound_click', p); }
    else if (a.dataset.event) track(a.dataset.event, p);
  }, true);
  // viewer, carousel and other widgets fire tcp:track with {name, params}
  document.addEventListener('tcp:track', function (ev) { var d = ev.detail || {}; if (d.name) track(d.name, d.params || {}); });
  // site.js fires this after the contact form is sent; only the chosen topic goes to Google, never name, email or message
  document.addEventListener('tcp:form-sent', function (ev) { track('form_sent', { topic: (ev.detail && ev.detail.topic) || '', placement: (ev.detail && ev.detail.placement) || 'contact' }); });
})();
