/* The Clarity Protocol — small, calm interactions. No libraries. */
(function () {
  var doc = document.documentElement;
  doc.classList.add('js'); window.TCPJS = 1;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Hero title: each word rises out of its own mask, line by line
  var title = document.querySelector('.hero-title');
  if (title) {
    var k = 0;
    title.querySelectorAll('.l1, .l2').forEach(function (line) {
      line.setAttribute('aria-hidden', 'true');
      line.innerHTML = line.textContent.trim().split(/\s+/).map(function (w) {
        return '<span class="w"><span style="animation-delay:' + (0.25 + (k++) * 0.14) + 's">' + w + '</span></span>';
      }).join(' ');
    });
  }

  // Section titles: same rise, triggered on scroll (done by the reveal observer below)
  document.querySelectorAll('.display:not(.hero-title)').forEach(function (h) {
    if (h.querySelector('br')) return; // keep manual line breaks as they are
    h.innerHTML = h.textContent.trim().split(/\s+/).map(function (w, i) {
      return '<span class="w"><span style="transition-delay:' + (i * 0.06) + 's">' + w + '</span></span>';
    }).join(' ');
  });

  // Header turns solid after scrolling
  var header = document.querySelector('.site-header');
  var onScroll = function () { header.classList.toggle('scrolled', window.scrollY > 40); };
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  // Mobile menu: opens full screen; closes with the X, a link, Escape, or when the screen becomes wide
  var toggle = document.querySelector('.nav-toggle');
  function setMenu(open) {
    document.body.classList.toggle('nav-open', open);
    toggle.setAttribute('aria-expanded', open);
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    document.documentElement.style.overflow = document.body.style.overflow = open ? 'hidden' : '';
  }
  toggle.addEventListener('click', function () { setMenu(!document.body.classList.contains('nav-open')); });
  document.querySelectorAll('.nav a').forEach(function (a) { a.addEventListener('click', function () { setMenu(false); }); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && document.body.classList.contains('nav-open')) { setMenu(false); toggle.focus(); } });
  var wide = window.matchMedia('(min-width: 761px)');
  var onWide = function () { if (wide.matches) setMenu(false); };
  if (wide.addEventListener) wide.addEventListener('change', onWide); else if (wide.addListener) wide.addListener(onWide);

  // Fallback light (when WebGL is not available): the CSS glow follows the cursor in every blue section
  if (!reduce && window.matchMedia('(pointer: fine)').matches) {
    var glowSecs = Array.prototype.filter.call(document.querySelectorAll('section'), function (s) { return s.querySelector(':scope > .glow'); });
    window.addEventListener('mousemove', function (e) {
      glowSecs.forEach(function (sec) {
        if (sec.classList.contains('has-fx')) return;
        var r = sec.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) return;
        var g = sec.querySelector(':scope > .glow');
        g.style.left = ((e.clientX - r.left) / r.width * 100) + '%';
        g.style.top = ((e.clientY - r.top) / r.height * 100) + '%';
      });
    }, { passive: true });
  }

  // Marquee pause / play
  document.querySelectorAll('.marquee').forEach(function (m) {
    var b = m.querySelector('.marquee-toggle');
    if (reduce) m.classList.add('paused');
    b.addEventListener('click', function () {
      var p = m.classList.toggle('paused');
      b.setAttribute('aria-pressed', p);
      b.setAttribute('aria-label', p ? 'Play the moving text' : 'Pause the moving text');
    });
  });

  // Accordions
  document.querySelectorAll('.acc-btn').forEach(function (btn) {
    var body = document.getElementById(btn.getAttribute('aria-controls'));
    body.hidden = false;
    btn.addEventListener('click', function () {
      var open = btn.getAttribute('aria-expanded') !== 'true';
      btn.setAttribute('aria-expanded', open);
      body.classList.toggle('open', open);
    });
  });

  // Screenshot mode (#shot): show everything at once, load all images
  if (location.hash === '#shot') { document.querySelectorAll('img').forEach(function (i) { i.loading = 'eager'; }); reduce = true; }

  // Reveal on scroll
  var els = document.querySelectorAll('.reveal, .display:not(.hero-title), .lead, .acc-item, .ticks li, .svc');
  // stagger siblings so groups cascade in
  els.forEach(function (el) {
    var sibs = Array.prototype.filter.call(el.parentElement.children, function (c) { return c.classList.contains('reveal') || c.classList.contains('acc-item') || c.tagName === 'LI' || c.classList.contains('svc'); });
    var i = sibs.indexOf(el); if (i > 0) el.style.setProperty('--d', (i * 0.09).toFixed(2) + 's');
  });
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
    els.forEach(function (el) { io.observe(el); });
  } else {
    els.forEach(function (el) { el.classList.add('in'); });
  }

  // Gentle parallax on framed images
  var frames = document.querySelectorAll('.feature-img img, .service-img img, .founder-img img');
  if (frames.length && !reduce) {
    var ticking = false;
    var par = function () {
      var vh = window.innerHeight;
      frames.forEach(function (im) {
        var r = im.parentElement.getBoundingClientRect();
        if (r.bottom < 0 || r.top > vh) return;
        var k = ((r.top + r.height / 2) - vh / 2) / vh; // -1..1
        im.style.setProperty('--py', (k * -5).toFixed(2) + '%');
      });
      ticking = false;
    };
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(par); } }, { passive: true });
    par();
  }

  // Contact form: preselect topic from ?topic=, send with Web3Forms
  var form = document.getElementById('contact-form');
  if (form) {
    var t = new URLSearchParams(location.search).get('topic');
    if (t && form.topic.querySelector('option[value="' + t + '"]')) form.topic.value = t;
    var status = form.querySelector('.form-status');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!form.checkValidity()) { status.textContent = 'Please fill in your name, a valid email and a message.'; form.reportValidity(); return; }
      if (!form.dataset.key) { status.textContent = 'The form is not connected yet.'; return; }
      status.textContent = 'Sending…';
      fetch(form.action, { method: 'POST', headers: { Accept: 'application/json' }, body: new FormData(form) })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (d.success) { var topic = form.topic.value; form.reset(); status.textContent = 'Thank you! Your message is on its way.'; document.dispatchEvent(new CustomEvent('tcp:form-sent', { detail: { topic: topic } })); }
          else { status.textContent = 'Sorry, something went wrong. Please try again.'; }
        })
        .catch(function () { status.textContent = 'Sorry, something went wrong. Please try again.'; });
    });
  }
})();

/* Contact flow (same pattern as the Colours by Pia Miriam booking form):
   step 1 pick a topic (moves on by itself), step 2 details, step 3 name + email.
   ?topic=writing (etc.) in the link pre-selects the topic and starts at step 2. */
(function () {
  var f = document.getElementById('flow-form');
  if (!f) return;
  var steps = [].slice.call(f.querySelectorAll('.step')), n = steps.length, i = 0;
  var back = f.querySelector('.back'), next = f.querySelector('.next'), send = f.querySelector('.send');
  var val = function (name) { var x = f.querySelector('[name="' + name + '"]:checked'); return x ? x.value : ''; };
  var vals = function (name) { return [].slice.call(f.querySelectorAll('[name="' + name + '"]:checked')).map(function (x) { return x.value; }); };
  var bad = function (el) { el.classList.add('bad'); setTimeout(function () { el.classList.remove('bad'); }, 900); };
  function show(k) {
    i = k; steps.forEach(function (s, j) { s.hidden = j !== i; });
    back.hidden = i === 0; next.hidden = i === n - 1; send.hidden = i !== n - 1;
    f.querySelector('.cur').textContent = i + 1;
    f.querySelector('.bar').style.width = ((i + 1) / n * 100) + '%';
    var topic = val('topic'), writing = topic === 'writing', msg = f.message;
    var ow = f.querySelector('.only-writing'); if (ow) ow.hidden = !writing;
    if (msg.dataset.ph) { msg.placeholder = writing ? msg.dataset.phWriting : topic === 'waitlist' ? msg.dataset.phWaitlist : msg.dataset.ph; msg.setAttribute('aria-label', msg.placeholder); }
    var wl = topic === 'waitlist', cw = f.querySelector('.consent-waitlist');
    if (cw) { cw.hidden = !wl; f.querySelector('.consent').hidden = wl; }
    send.textContent = wl ? f.dataset.sendWaitlist : f.dataset.send;
  }
  function ok() {
    var s = steps[i];
    if (i === 0 && !val('topic')) { bad(s.querySelector('.opts')); return false; }
    if (i === 1 && ['writing', 'waitlist', 'preorder'].indexOf(val('topic')) < 0 && !f.message.value.trim()) { bad(f.message); f.message.focus(); return false; }
    if (i === n - 1) {
      if (!f.name.value.trim()) { bad(f.name); f.name.focus(); return false; }
      if (!/^\S+@\S+\.\S+$/.test(f.email.value.trim())) { bad(f.email); f.email.focus(); return false; }
    }
    return true;
  }
  next.addEventListener('click', function () { if (ok()) show(i + 1); });
  back.addEventListener('click', function () { show(i - 1); });
  f.addEventListener('change', function (ev) { if (ev.target.name === 'topic') setTimeout(function () { if (ok()) show(i + 1); }, 220); });
  var t = new URLSearchParams(location.search).get('topic');
  var pre = t && f.querySelector('[name="topic"][value="' + t + '"]');
  if (pre) { pre.checked = true; show(1); } else show(0);
  f.addEventListener('submit', function (ev) {
    ev.preventDefault();
    if (!ok() || f.botcheck.checked) return;
    if (!f.dataset.key) { alert('The form is not connected yet.'); return; }
    var topicLabel = (f.querySelector('[name="topic"]:checked + span') || {}).textContent || val('topic');
    var data = {
      access_key: f.dataset.key, subject: 'New message: ' + topicLabel, from_name: f.name.value.trim(),
      Name: f.name.value.trim(), email: f.email.value.trim(), Topic: topicLabel,
      Needs: vals('types').join(', ') || '-', Brand: (f.brand && f.brand.value || '').trim() || '-', Message: f.message.value.trim() || '-'
    };
    var label = send.textContent; send.disabled = true; send.textContent = f.dataset.sending;
    fetch('https://api.web3forms.com/submit', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(data) })
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (!j.success) throw 0;
        f.hidden = true; f.parentElement.querySelector(['waitlist', 'preorder'].indexOf(val('topic')) > -1 ? '.flow-done-waitlist' : '.flow-done:not(.flow-done-waitlist)').hidden = false;
        document.dispatchEvent(new CustomEvent('tcp:form-sent', { detail: { topic: val('topic'), placement: f.dataset.placement || 'contact' } }));
      })
      .catch(function () { alert(f.dataset.error); })
      .then(function () { send.disabled = false; send.textContent = label; });
  });
})();

// iPhone/iPad only show the pressed (:active) look when the page listens to touches
document.addEventListener('touchstart', function () {}, { passive: true });
