/* The Space Clock's picture: the Earth's horizon, seen from above, over the place this minute
   happened.

   The night side of the Earth lies along the bottom, its curved edge carries the thin bright
   line of air, there are stars above, and a sunrise is coming up on the right. The ground is the
   real Earth. When the sentence changes, the Earth slides round underneath until the place the
   sentence is about sits in the middle of the ground: the launch site for a launch, Mission
   Control in Houston for something an astronaut said. A small mark there blinks, with the
   place's name. For a short hop the Earth only slides. For a long one the view also rises, far
   enough to see the Earth turn, and comes back down.

   It is drawn by the graphics card (WebGL): for every point of the picture, a line of sight from
   a camera above the Earth, which either meets the ground or passes over it through the air.
   The land's shape is real (data/land.json, the coastlines the Transit Clock draws). The cloud,
   the city lights and the colours are made up by the shader, so this is a likeness, not a
   photograph. Where each place is comes from data/places.json.

   ?sec=NN holds the picture still. With reduced motion the Earth jumps to the place. */
window.SpaceGraphics = window.SpaceGraphics || {};
window.SpaceGraphics.horizon = function (flat) {
  /* The page's own canvas is already set up for flat drawing, and a canvas can only be one
     kind. So this picture gets a canvas of its own in the same place, and the page's is put away. */
  const canvas = document.createElement("canvas");
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", "The Earth's horizon at night, with the place this minute is about in the middle of the ground.");
  flat.after(canvas); flat.style.display = "none";
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const held = new URLSearchParams(location.search).has("sec");
  const gl = canvas.getContext("webgl", { antialias: false, premultipliedAlpha: false, preserveDrawingBuffer: held });
  const wrap = canvas.parentElement;
  wrap.style.position = "relative";

  /* The mark on the place, and the name beside it. They are ordinary page elements laid over
     the canvas, so the name is set in the page's own type. The mark stays; only the name changes. */
  const css = document.createElement("style");
  css.textContent = `
    .here { position: absolute; left: 50%; transform: translateY(-50%); pointer-events: none; display: flex; align-items: center; gap: 13px;
      font-family: var(--mono); font-size: 11px; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; color: #f4f7ff;
      text-shadow: 0 1px 6px rgba(2, 6, 18, .95), 0 0 2px rgba(2, 6, 18, .95); transition: opacity .5s ease; white-space: nowrap; }
    .here.off { opacity: 0; }
    .here i { position: relative; flex: none; width: 8px; height: 8px; margin-left: -4px; border-radius: 50%; background: #ffe2b4; box-shadow: 0 0 10px 2px rgba(255, 201, 138, .85); animation: here-blink 1.8s ease-in-out infinite; }
    .here i::after { content: ""; position: absolute; inset: -3px; border-radius: 50%; border: 1.5px solid #ffd9a0; animation: here-ping 1.8s cubic-bezier(.2, .6, .3, 1) infinite; }
    .here span { position: relative; top: 7px; transition: opacity .45s ease; }
    .here span.off { opacity: 0; }
    .here small { display: block; font-size: 10px; font-weight: 400; letter-spacing: .12em; color: rgba(214, 224, 250, .8); margin-top: 3px; }
    .here.narrow { flex-direction: column; gap: 8px; transform: translate(-50%, -4px); text-align: center; }
    .here.narrow i { margin-left: 0; }
    .here.narrow span { top: 0; }
    @keyframes here-ping { from { transform: scale(1); opacity: .9; } to { transform: scale(4.4); opacity: 0; } }
    @keyframes here-blink { 0%, 100% { opacity: 1; } 50% { opacity: .55; } }
    @media (prefers-reduced-motion: reduce) { .here i, .here i::after { animation: none; } }`;
  document.head.append(css);
  const mark = document.createElement("div");
  mark.className = "here off";
  mark.innerHTML = "<i></i><span></span>";
  wrap.append(mark);
  const label = mark.querySelector("span");
  if (held || calm) { mark.style.transition = "none"; label.style.transition = "none"; }

  if (!gl) { canvas.style.height = "240px"; canvas.style.background = "#060a18"; }   // nothing to draw with: a plain dark sky, and still the name

  /* The shader: what colour each point of the picture is. */
  const VERT = "attribute vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }";
  const FRAG = `
    precision highp float;
    uniform vec2 uRes; uniform vec3 uCam, uF, uU, uSun; uniform float uTan, uT, uPx; uniform vec4 uTurn; uniform sampler2D uLand;
    float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    vec2 hash2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
    float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
      return mix(mix(hash(i), hash(i + vec2(1., 0.)), f.x), mix(hash(i + vec2(0., 1.)), hash(i + vec2(1., 1.)), f.x), f.y); }
    float fbm(vec2 p) { float a = .5, s = 0.; for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.03 + 7.1; a *= .5; } return s; }
    float lights(vec2 c, float tight) {                      // one town in each square of a grid, some bright, most faint
      vec2 id = floor(c); float d = length(fract(c) - .2 - hash2(id) * .6), b = hash(id + 3.7);
      return exp(-d * d * tight) * b * b * b;
    }
    vec3 stars(vec2 px) {
      vec3 c = vec3(0.);
      float s = hash(floor(px / (1.5 * uPx)));                                   // a dusting of fine stars
      if (s > .9962) c += vec3(.85, .9, 1.) * pow((s - .9962) / .0038, 1.5) * (.6 + .4 * sin(uT * 1.1 + s * 400.));
      vec2 cell = px / (46. * uPx), id = floor(cell);                            // and a few larger ones, each with a soft edge
      float b = hash(id + 7.3);
      if (b > .5) { float d = length(cell - id - .15 - hash2(id) * .7) * 46.;
        c += mix(vec3(.8, .87, 1.), vec3(1., .9, .78), hash(id + 2.1)) * (b - .5) * 2.2 * exp(-d * d / 2.) * (.75 + .25 * sin(uT * .7 + b * 60.)); }
      return c;
    }
    void main() {
      vec2 ndc = (gl_FragCoord.xy * 2. - uRes) / uRes.y;
      vec3 rd = normalize(uF + ndc.x * uTan * vec3(1., 0., 0.) + ndc.y * uTan * uU);      // this point's line of sight
      float b = dot(uCam, rd), cc = dot(uCam, uCam), disc = b * b - cc + 1.;
      float h = sqrt(max(cc - b * b, 0.)) - 1.;          // how high over the ground the line passes at its closest (below 0: it meets the ground)
      float hh = max(h, 0.);
      vec3 near = normalize(uCam - b * rd);              // the part of the Earth's edge this line passes
      float sun = smoothstep(-.34, .10, dot(near, uSun));   // how much sunrise there is on that part of the edge

      // the sky: near black, stars, and the air along the edge of the Earth
      vec3 sky = vec3(.006, .010, .028) + stars(gl_FragCoord.xy) * smoothstep(0., .03, hh);
      sky += mix(vec3(.30, .56, 1.), vec3(1., .96, .88), sun) * exp(-hh * 300.) * (.5 + 2.4 * sun);       // the thin bright line
      sky += vec3(.16, .40, 1.) * exp(-hh * 60.) * (.22 + .9 * sun);                                     // the blue above it
      sky += vec3(.50, .85, .62) * exp(-pow((hh - .024) / .007, 2.)) * .10 * (1. - sun);                 // the faint green band of airglow
      float toSun = max(dot(rd, uSun), 0.);
      sky += vec3(1., .80, .58) * pow(toSun, 60.) * .5 * exp(-hh * 6.) + vec3(1., .92, .78) * pow(toSun, 500.) * .7 * exp(-hh * 22.);   // the sunrise itself
      vec3 col = sky;

      if (disc > 0. && b < 0.) {
        vec3 n = uCam + (-b - sqrt(disc)) * rd;          // where the line meets the ground
        // turn that into a point on the Earth: tilt by latitude, then spin by longitude
        vec3 t = vec3(n.x, n.y * uTurn.y + n.z * uTurn.x, -n.y * uTurn.x + n.z * uTurn.y);
        vec3 w = vec3(t.x * uTurn.w + t.z * uTurn.z, t.y, -t.x * uTurn.z + t.z * uTurn.w);
        float lat = asin(clamp(w.y, -1., 1.)), lon = atan(w.x, w.z);
        float land = smoothstep(.3, .7, texture2D(uLand, vec2(lon / 6.2831853 + .5, .5 - lat / 3.14159265)).r);
        vec2 k = w.xz * 3. + w.y * vec2(2.3, -1.7);          // a way of walking over the sphere for the noise
        float dry = fbm(k * 2.4 + 3.);
        float ice = smoothstep(1.02, 1.2, abs(lat) + dry * .12);
        float cloud = smoothstep(.5, .82, fbm(k * 1.5 + vec2(uT * .004, 0.)));
        float mu = max(dot(n, -rd), 0.);                     // 1 looking straight down, 0 along the ground

        // by night: dark sea, land a shade lighter, thin cloud, and the lights of towns
        vec3 night = mix(vec3(.010, .022, .058), mix(vec3(.040, .058, .088), vec3(.066, .070, .082), smoothstep(.4, .7, dry)), land);
        night = mix(night, vec3(.12, .15, .20), ice);
        night = mix(night, vec3(.085, .115, .18), cloud * .42);
        vec2 ll = vec2(lon, lat) * 57.2958;
        float region = smoothstep(.52, .80, fbm(ll * .30 + 11.)) * (.25 + .75 * smoothstep(.3, .7, noise(ll * 1.9 + 4.)));
        float towns = lights(ll * 7., 34.) + lights(ll * 2.6 + 9.3, 16.) * 1.6;
        night += vec3(1., .78, .48) * land * (1. - ice) * region * (towns * smoothstep(0., .3, mu) * 1.5 + .05) * (1. - cloud * .7);

        // by day, where the sunrise has reached
        vec3 sea = mix(vec3(.012, .06, .19), vec3(.03, .17, .40), mu);
        vec3 ground = mix(vec3(.09, .19, .08), vec3(.40, .34, .21), smoothstep(.38, .68, dry + .22 - abs(lat) * .22));
        vec3 surf = mix(mix(sea, mix(ground, vec3(.88, .92, .97), ice), land), vec3(.96, .97, 1.), cloud * .8);
        float dl = dot(n, uSun), day = smoothstep(-.10, .22, dl);
        vec3 e = mix(night, surf * (.25 + max(dl, 0.)), day);
        e += vec3(1., .55, .25) * .10 * smoothstep(-.16, 0., dl) * (1. - smoothstep(0., .25, dl));       // the warm edge of the dawn
        e += mix(vec3(.10, .24, .60), vec3(.55, .70, 1.), sun) * (pow(1. - mu, 4.) * .5 + exp(h * 45.) * .35) * (.35 + .9 * sun);   // the haze toward the edge

        float px = sqrt(cc - 1.) * uTan * 2. / uRes.y;       // one picture point, at the edge of the Earth
        col = mix(e, sky, smoothstep(-1.5 * px, 0., h));
      }
      gl_FragColor = vec4(col, 1.);
    }`;

  let prog = null, U = {}, ready = false;
  if (gl) {
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.warn("horizon shader:", gl.getShaderInfoLog(s)); return s; };
    prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(prog); gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const at = gl.getAttribLocation(prog, "p"); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
    for (const u of ["uRes", "uCam", "uF", "uU", "uSun", "uTan", "uT", "uPx", "uTurn", "uLand"]) U[u] = gl.getUniformLocation(prog, u);
  }

  /* The land: the coastlines, filled in on a flat map of the world, handed to the shader as plain
     pixels. (Handing the map canvas itself over broke the picture in testing.) */
  const places = {};
  fetch("data/places.json").then(r => r.json()).then(p => { Object.assign(places, p); aim(); }).catch(() => {});
  if (gl) fetch("data/land.json").then(r => r.json()).then(land => {
    const MW = gl.getParameter(gl.MAX_TEXTURE_SIZE) >= 4096 ? 4096 : 2048, MH = MW / 2;
    const map = document.createElement("canvas"); map.width = MW; map.height = MH;
    const m = map.getContext("2d", { willReadFrequently: true });
    m.fillStyle = "#000"; m.fillRect(0, 0, MW, MH); m.fillStyle = "#fff";
    for (const ring of land.rings) {
      let x = 0, y = 0; m.beginPath();
      for (let i = 0; i < ring.length; i += 2) {
        x += ring[i]; y += ring[i + 1];
        const px = (x / land.scale + 180) / 360 * MW, py = (90 - y / land.scale) / 180 * MH;
        if (i) m.lineTo(px, py); else m.moveTo(px, py);
      }
      m.closePath(); m.fill();
    }
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, m.getImageData(0, 0, MW, MH));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    ready = true; draw();
  }).catch(() => {});

  /* The camera. Distances are in Earth radii, so the ground is at 1.
     HIGH: how far the camera is from the Earth's middle (1.15 is about 950 km up).
     BACK: how far short of the place the camera sits, so that it looks across the place toward the horizon.
     TAN: half the picture's height as a slope (about 50 degrees from top to bottom).
     PLACE: where the place sits in the picture, from -1 at the bottom to 1 at the top. */
  const HIGH = 1.15, BACK = 9 * Math.PI / 180, TAN = Math.tan(25 * Math.PI / 180), PLACE = -.44;
  function camera(d) {
    const sb = Math.sin(BACK), cb = Math.cos(BACK);
    const down = Math.atan2(sb, d - cb) + Math.atan(-PLACE * TAN);       // how far up from straight down the camera points
    const s = Math.sin(down), c = Math.cos(down);
    // straight up from the camera is (0, -sb, cb); "north along the ground" is (0, cb, sb)
    return { at: [0, -sb * d, cb * d], f: [0, sb * c + cb * s, -cb * c + sb * s], u: [0, -sb * s + cb * c, cb * s + sb * c] };
  }
  /* The Sun: just under the horizon, well round to the right. It stays there, so the sunrise is always on the right. */
  const SUN = (() => {
    const sb = Math.sin(BACK), cb = Math.cos(BACK), th = Math.asin(1 / HIGH) - 3.5 * Math.PI / 180, az = 50 * Math.PI / 180;
    const st = Math.sin(th), ct = Math.cos(th);
    return [st * Math.sin(az), sb * ct + cb * st * Math.cos(az), -cb * ct + sb * st * Math.cos(az)];
  })();

  /* Size: wide and fairly low. */
  let W = 0, H = 0; const dpr = Math.min(2, devicePixelRatio || 1);
  function resize() {
    const w = canvas.clientWidth; if (!w) return;
    if (w === W && canvas.width === Math.round(W * dpr)) return;        // nothing changed: leave the picture alone
    W = w;
    H = Math.round(Math.min(460, Math.max(230, W * .42)));
    canvas.style.height = H + "px";
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    mark.style.top = (canvas.offsetTop + H * (.5 - PLACE / 2)) + "px";
    mark.classList.toggle("narrow", W < 560);        // on a phone the name goes under the mark, not beside it
    draw();
  }

  /* Where the Earth is turned to now (lat, lon), where this turn started, where it is going,
     how long it takes, and how far the view rises on the way. */
  let now = [20, -40], from = now, to = now, began = 0, took = 2400, rise = 0, first = true, wanted = null;
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const apart = (a, b) => {                              // the angle between two places, in degrees
    const r = Math.PI / 180, x = Math.sin(a[0] * r) * Math.sin(b[0] * r) + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.cos((a[1] - b[1]) * r);
    return Math.acos(Math.max(-1, Math.min(1, x))) / r;
  };
  function draw() {
    if (!gl || !ready || !W) return;
    const t = performance.now(), k = calm || held ? 1 : Math.min(1, (t - began) / took), e = ease(k);
    now = [from[0] + (to[0] - from[0]) * e, from[1] + (to[1] - from[1]) * e];
    const la = now[0] * Math.PI / 180, lo = now[1] * Math.PI / 180;
    const cam = camera(HIGH + rise * Math.pow(Math.sin(Math.PI * e), 2));
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform2f(U.uRes, canvas.width, canvas.height);
    gl.uniform3fv(U.uCam, cam.at); gl.uniform3fv(U.uF, cam.f); gl.uniform3fv(U.uU, cam.u); gl.uniform3fv(U.uSun, SUN);
    gl.uniform1f(U.uTan, TAN);
    gl.uniform1f(U.uT, held ? 0 : t / 1000);
    gl.uniform1f(U.uPx, dpr);
    gl.uniform4f(U.uTurn, Math.sin(la), Math.cos(la), Math.sin(lo), Math.cos(lo));
    gl.uniform1i(U.uLand, 0);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  function loop() { if (!document.hidden) draw(); if (!calm && !held) requestAnimationFrame(loop); }

  /* Which place the sentence is about: the first part of its small line that is a place we know. */
  let naming = 0;
  function aim() {
    if (!wanted) { mark.classList.add("off"); return; }
    let name = "";
    if (wanted.k === "crew") name = "Mission Control, Houston";
    else for (const part of wanted.u.split(" · ")) if (places[part]) { name = part; break; }
    const spot = places[name];
    if (!spot) { mark.classList.add("off"); return; }
    const country = wanted.k === "crew" ? "" : spot[2];
    let lon = spot[1]; while (lon - now[1] > 180) lon -= 360; while (lon - now[1] < -180) lon += 360;   // go the short way round
    if (first) { now = [spot[0] * .7, lon - 40]; first = false; }       // the first time, start a little way off so the move is seen
    const far = apart(now, [spot[0], lon]);
    from = now; to = [spot[0], lon]; began = performance.now();
    took = 2200 + 1400 * Math.min(1, far / 120);                      // a longer way takes a little longer
    rise = 1.5 * Math.min(1, Math.max(0, (far - 12) / 70));            // and lifts the view higher on the way
    mark.classList.remove("off");
    label.classList.add("off");
    clearTimeout(naming);
    naming = setTimeout(() => {
      label.textContent = "";
      label.append(name, ...(country ? [Object.assign(document.createElement("small"), { textContent: country })] : []));
      label.classList.remove("off");
    }, calm || held ? 0 : far < 1 ? 250 : took * .7);
    draw();
  }

  new ResizeObserver(resize).observe(wrap);
  resize(); requestAnimationFrame(loop);
  return { show(item) { wanted = item; aim(); } };
};
