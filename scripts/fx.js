/* The Clarity Protocol — liquid light.
   A small WebGL shader: soft orange light over the brand blue that follows the cursor anywhere in a
   blue section. It is three soft blobs that trail each other (fast, medium, slow), so when the cursor
   moves the light stretches like liquid and when it stops the blobs flow back into one shape.
   One canvas per blue section, drawn only while on screen. Falls back to the CSS glow without WebGL
   or when the visitor prefers reduced motion. */
(function () {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  var VERT = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
  var FRAG = [
    // Recreates the original Squarespace "generative gradient" (hero settings saved in Kit-Pia/reference):
    // a radial gradient from orange #F8971F straight into the blue, centred on the cursor,
    // with a slow, smooth noise distortion (intensity 60, complexity 4, smoothness 100) that makes the edge flow.
    'precision mediump float;',
    'uniform vec2 res;uniform float t;uniform vec2 m1;uniform vec2 m2;uniform vec2 m3;uniform float sz;uniform float amp;uniform vec3 base;',
    'vec3 hash3(vec2 p){vec3 q=vec3(dot(p,vec2(127.1,311.7)),dot(p,vec2(269.5,183.3)),dot(p,vec2(419.2,371.9)));return fract(sin(q)*43758.5453);}',
    'float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);',
    ' float a=hash3(i).x,b=hash3(i+vec2(1,0)).x,c=hash3(i+vec2(0,1)).x,d=hash3(i+vec2(1,1)).x;',
    ' return mix(mix(a,b,u.x),mix(c,d,u.x),u.y);}',
    'float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<4;i++){v+=a*noise(p);p*=2.;a*=.5;}return v;}',
    // Matches the original, read pixel by pixel from Pia's live Squarespace preview (2026-11-25):
    // at rest a perfectly round glow, colour = straight mix of orange (248,151,31) and the blue,
    // amount = 1 - smoothstep(0, R, distance), R = 0.167 x section width. No wobble at rest.
    // While it travels (it drifts after the cursor in about 2.5 s) it stretches softly along the direction of travel.
    'void main(){',
    ' vec2 uv=gl_FragCoord.xy/res;float asp=res.x/res.y;vec2 p=vec2(uv.x*asp,uv.y);',
    ' vec2 c=vec2(m1.x*asp,m1.y);vec2 v=vec2(m2.x*asp,m2.y);',
    ' vec2 dv=p-c;',
    ' float g=1.-smoothstep(0.,sz,length(dv));',
    // same shape and fade as the original, the orange just a touch brighter
    ' vec3 orange=vec3(1.,.63,.16);',
    ' vec3 col=mix(base,orange,g);',
    ' gl_FragColor=vec4(col,1.);}'
  ].join('\n');

  function make(canvas) {
    var gl = canvas.getContext('webgl', { antialias: false, premultipliedAlpha: false, alpha: false });
    if (!gl) return null;
    function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null; }
    var vs = sh(gl.VERTEX_SHADER, VERT), fs = sh(gl.FRAGMENT_SHADER, FRAG);
    if (!vs || !fs) return null;
    var pr = gl.createProgram(); gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
    gl.useProgram(pr);
    var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    var u = {}; ['res', 't', 'm1', 'm2', 'm3', 'sz', 'amp', 'base'].forEach(function (k) { u[k] = gl.getUniformLocation(pr, k); });
    return { gl: gl, u: u };
  }

  var fxs = [];
  document.querySelectorAll('canvas.fx').forEach(function (cv, i) {
    var ctx = make(cv);
    if (!ctx) return;
    var sec = cv.parentElement;
    sec.classList.add('has-fx');
    cv.addEventListener('webglcontextlost', function () { sec.classList.remove('has-fx'); }); // fall back to the CSS light
    var home = [parseFloat(cv.dataset.x || '0.5'), parseFloat(cv.dataset.y || '0.5')];
    var bgEl = sec, bgc;  // base colour = the nearest solid background behind the light
    while (bgEl && (bgc = getComputedStyle(bgEl).backgroundColor) && /rgba\(.*,\s*0\)|transparent/.test(bgc)) bgEl = bgEl.parentElement;
    var bg = ((bgc || '').match(/[\d.]+/g) || [0, 1, 241]).slice(0, 3).map(function (v) { return v / 255; });
    fxs.push({ cv: cv, ctx: ctx, sec: sec, on: false, home: home, target: home.slice(),
      p1: home.slice(), p2: [0, 0], p3: home.slice(), bg: bg, sz: parseFloat(cv.dataset.size || '0.26'), seed: i * 17.3, energy: 0 });
  });
  if (!fxs.length) return;

  // The cursor is tracked on the whole window, so the light follows it anywhere inside each blue section.
  var mouse = null;
  window.addEventListener('mousemove', function (e) { mouse = [e.clientX, e.clientY]; }, { passive: true });
  document.addEventListener('mouseleave', function () { mouse = null; });

  // on touch screens, scrolling stirs the light instead of the cursor
  var lastY = window.scrollY;
  window.addEventListener('scroll', function () {
    var dy = Math.abs(window.scrollY - lastY); lastY = window.scrollY;
    fxs.forEach(function (f) { if (f.on) f.energy = Math.min(1, f.energy + dy / 900); });
  }, { passive: true });

  var io = new IntersectionObserver(function (es) { es.forEach(function (e) { fxs.forEach(function (f) { if (f.sec === e.target) f.on = e.isIntersecting; }); }); }, { rootMargin: '100px' });
  fxs.forEach(function (f) { io.observe(f.sec); });

  function ease(p, q, k) { p[0] += (q[0] - p[0]) * k; p[1] += (q[1] - p[1]) * k; }

  var dpr = Math.min(window.devicePixelRatio || 1, 1.5), t0 = performance.now();
  var last = performance.now();
  function frame(now) {
    var t = (now - t0) / 1000, dt = Math.min(0.1, (now - last) / 1000); last = now;
    fxs.forEach(function (f) {
      if (!f.on) return;
      var r = f.sec.getBoundingClientRect();
      var inside = mouse && mouse[0] >= r.left && mouse[0] <= r.right && mouse[1] >= r.top && mouse[1] <= r.bottom;
      if (inside) {
        var nx = (mouse[0] - r.left) / r.width, ny = 1 - (mouse[1] - r.top) / r.height; // GL: y goes up
        f.energy = Math.min(1, f.energy + Math.hypot(nx - f.target[0], ny - f.target[1]) * 0.8);
        var rh = Math.min(0.45, f.sz * f.sec.clientWidth / Math.max(1, f.sec.clientHeight)); // radius in section heights
        var rw = f.sz;                                                                         // radius in section widths
        f.target = [Math.min(1 - rw, Math.max(rw, nx)), Math.min(1 - rh, Math.max(rh, ny))];  // whole ball stays inside
        f.touched = true;
      } else if (f.touched) {
        // cursor left this section: the light stays where it was (no jump back)
      } else {
        // no cursor (phones, or before the mouse arrives): drift slowly around its spot.
        // In a tall blue area the spot follows the middle of the screen, so the light travels with the scroll.
        var hy = f.home[1];
        if (r.height > innerHeight * 1.3) hy = 1 - Math.min(1, Math.max(0, (innerHeight * 0.45 - r.top) / r.height));
        f.target = [f.home[0] + Math.sin(t * 0.21 + f.seed) * 0.05, hy + Math.cos(t * 0.17 + f.seed) * 0.03];
      }
      var rh2 = Math.min(0.45, f.sz * f.sec.clientWidth / Math.max(1, f.sec.clientHeight)), rw2 = f.sz;
      f.target = [Math.min(1 - rw2, Math.max(rw2, f.target[0])), Math.min(1 - rh2, Math.max(rh2, f.target[1]))]; // never cut by an edge
      // Spring (critically damped): the light picks up speed gently, glides, and settles without a hard stop.
      // Positions are in pixels so it moves at the same pace across tall and short sections.
      var W = f.sec.clientWidth, H = Math.max(1, f.sec.clientHeight), om = 1.9, n = 4, hdt = dt / n;
      for (var i = 0; i < n; i++) {
        var ax = om * om * (f.target[0] - f.p1[0]) * W - 2 * om * f.p2[0];
        var ay = om * om * (f.target[1] - f.p1[1]) * H - 2 * om * f.p2[1];
        var sp = 1400; // px/s top speed, so a far jump is a calm glide
        f.p2[0] += ax * hdt; f.p2[1] += ay * hdt;
        var m = Math.hypot(f.p2[0], f.p2[1]); if (m > sp) { f.p2[0] *= sp / m; f.p2[1] *= sp / m; }
        f.p1[0] += f.p2[0] * hdt / W; f.p1[1] += f.p2[1] * hdt / H;
      }
      f.energy *= Math.pow(0.96, dt * 60);
      var q = Math.min(dpr * 0.75, Math.sqrt(900000 / Math.max(1, f.sec.clientWidth * f.sec.clientHeight))); // max ~0.9 MP: blurry light, low res is fine
      var w = Math.round(f.sec.clientWidth * q), h = Math.round(f.sec.clientHeight * q);
      if (f.cv.width !== w || f.cv.height !== h) { f.cv.width = w; f.cv.height = h; }
      var gl = f.ctx.gl, u = f.ctx.u;
      gl.viewport(0, 0, w, h);
      var sz = Math.max(f.sz * w, 150 * q) / h; // 0.167 x width like the original, but never smaller than ~150px (phones)
      gl.uniform2f(u.res, w, h); gl.uniform1f(u.t, t + f.seed);
      gl.uniform2f(u.m1, f.p1[0], f.p1[1]); gl.uniform2f(u.m2, f.p2[0], f.p2[1]); gl.uniform2f(u.m3, f.p3[0], f.p3[1]);
      gl.uniform1f(u.sz, sz); gl.uniform1f(u.amp, f.energy * 0.08); gl.uniform3f(u.base, f.bg[0], f.bg[1], f.bg[2]);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    });
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
