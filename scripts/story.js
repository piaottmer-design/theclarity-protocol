/* The Clarity Protocol — scroll storytelling for the home page. No libraries.
   1. The problem: words light up one by one as you scroll, then the punch line lands.
   2. The system: the pillar nearest the middle of the screen lights up; a thin line shows progress.
   3. The book: the cover tilts in 3D with the cursor and catches the light.
   Never forced scroll: nothing pins the page or turns vertical scrolling into sideways movement (Pia, 2026-11-25).
   Everything stays readable without JavaScript. */
(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fine = window.matchMedia('(pointer: fine)').matches;
  var clamp = function (v, a, b) { return Math.max(a, Math.min(b, v)); };
  var jobs = [];

  // 1. The problem: no scroll-linked effect (Pia: never forced scroll). Everything is visible.
  document.querySelectorAll('[data-words]').forEach(function (el) { el.closest('section').classList.add('lit'); });

  // 2. pillars
  document.querySelectorAll('.pillar-list').forEach(function (list) {
    var items = list.querySelectorAll('[data-pillar]'), bar = list.closest('section').querySelector('.pillars-progress span');
    jobs.push(function (vh) {
      var best = 0, bestD = 1e9;
      items.forEach(function (it, i) {
        var r = it.getBoundingClientRect(), d = Math.abs(r.top + r.height / 2 - vh * 0.5);
        if (d < bestD) { bestD = d; best = i; }
      });
      items.forEach(function (it, i) { it.classList.toggle('on', i === best); });
      if (bar) bar.style.transform = 'scaleY(' + ((best + 1) / items.length).toFixed(3) + ')';
    });
  });

  // 3. book tilt
  document.querySelectorAll('[data-tilt]').forEach(function (stage) {
    var obj = stage.querySelector('.book-obj');
    if (reduce || !fine) return;
    var tx = 0, ty = 0, cx = 0, cy = 0, run = false;
    function step() {
      cx += (tx - cx) * 0.08; cy += (ty - cy) * 0.08;
      obj.style.transform = 'rotateY(' + (-18 + cx * 16).toFixed(2) + 'deg) rotateX(' + (6 - cy * 10).toFixed(2) + 'deg)';
      obj.style.setProperty('--sx', (50 + cx * 40).toFixed(1) + '%');
      obj.style.setProperty('--sy', (30 + cy * 30).toFixed(1) + '%');
      if (Math.abs(tx - cx) + Math.abs(ty - cy) > 0.001) requestAnimationFrame(step); else run = false;
    }
    window.addEventListener('mousemove', function (e) {
      var r = stage.getBoundingClientRect();
      if (r.bottom < 0 || r.top > window.innerHeight) return;
      tx = clamp((e.clientX - (r.left + r.width / 2)) / (window.innerWidth / 2), -1, 1);
      ty = clamp((e.clientY - (r.top + r.height / 2)) / (window.innerHeight / 2), -1, 1);
      if (!run) { run = true; requestAnimationFrame(step); }
    }, { passive: true });
  });

  if (!jobs.length) return;
  var ticking = false;
  function run() { var vh = window.innerHeight; jobs.forEach(function (j) { j(vh); }); ticking = false; }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(run); } }, { passive: true });
  window.addEventListener('resize', run);
  run();
})();
