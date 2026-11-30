// Fake handheld night camera: the wall photo sways + trembles, dark, noisy, slightly blurred.
// Every frame carries its number in black/white blocks (top-left), so for the frame that is on screen we know
// exactly where the wall (and so the mural) really is. Compare with where the mural is drawn.
for (let i = 0; i < 40 && document.getElementById('go').disabled; i++) await new Promise(r => setTimeout(r, 250));
const img = new Image(); img.src = 'wall_full.jpg'; await img.decode();
const c = document.createElement('canvas'); c.width = 720; c.height = 1280; const g = c.getContext('2d');
const noise = [0, 1, 2, 3].map(() => { const n = document.createElement('canvas'); n.width = 360; n.height = 640; const ng = n.getContext('2d'); const id = ng.createImageData(360, 640); for (let i = 0; i < id.data.length; i += 4) { const v = Math.random() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 60; } ng.putImageData(id, 0, 0); return n; });
const T = new Map(); let fid = 1;
const T0 = performance.now();
let jx = 0, jy = 0;
function draw() {
  const t = (performance.now() - T0) / 1000;
  jx = jx * 0.6 + (Math.random() - 0.5) * 5; jy = jy * 0.6 + (Math.random() - 0.5) * 5;    // hand tremor
  const s = 1.25 * (1.15 + 0.06 * Math.sin(t * 2.1)), r = 0.03 * Math.sin(t * 1.3);
  const tx = 360 + 70 * Math.sin(t * 3.4) + jx, ty = 640 + 45 * Math.sin(t * 2.6 + 1) + jy;
  // wall px (u,v) -> canvas: rotate+scale about wall centre, then translate
  const a = s * Math.cos(r), b = s * Math.sin(r);
  const m = [a, b, -b, a, tx - (a * 288 - b * 512), ty - (b * 288 + a * 512)];   // setTransform(a,b,c,d,e,f)
  g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#000'; g.fillRect(0, 0, 720, 1280);
  g.filter = 'blur(1.2px) brightness(0.55)';
  g.setTransform(...m); g.drawImage(img, 0, 0);
  g.filter = 'none'; g.setTransform(1, 0, 0, 1, 0, 0);
  g.drawImage(noise[fid % 4], 0, 0, 720, 1280);
  const id = fid++ & 0xffff;
  for (let k = 0; k < 16; k++) { g.fillStyle = (id >> k) & 1 ? '#fff' : '#000'; g.fillRect(k * 14, 0, 14, 14); g.fillStyle = (id >> k) & 1 ? '#000' : '#fff'; g.fillRect(k * 14, 14, 14, 14); }
  T.set(id, m);
}
setInterval(draw, 16);
navigator.mediaDevices.getUserMedia = async () => c.captureStream(60);
document.getElementById('go').click();
for (let i = 0; i < 60 && !window.__arStarted; i++) await new Promise(r => setTimeout(r, 500));
await new Promise(r => setTimeout(r, 3000));
const MUR = [[35, 248], [531, 248], [531, 744], [35, 744]];
const cont = document.getElementById('ar');
let lastId = -1; const E = [];
const t1 = performance.now();
const cf = document.querySelector('#ar canvas:not([data-engine])');
while (performance.now() - t1 < 8000) {
  await new Promise(r => requestAnimationFrame(r));
  const cam = [...document.querySelectorAll('#ar canvas')].find(x => x.style.zIndex === '-1');
  const q = window.__muralQuad; if (!cam || !q) continue;
  const d = cam.getContext('2d').getImageData(0, 0, 16 * 14, 28).data;
  let id = 0, bad = false; for (let k = 0; k < 16; k++) { const a = d[(7 * 16 * 14 + k * 14 + 7) * 4], b = d[(21 * 16 * 14 + k * 14 + 7) * 4]; if (Math.abs(a - b) < 100) bad = true; if (a > b) id |= 1 << k; }
  if (bad) { window.__badIds = (window.__badIds || 0) + 1; continue; }
  if (id === lastId || !T.has(id)) continue; lastId = id;
  const m = T.get(id), st = window.__muralQuad && document.querySelector('video').style;
  const L = parseFloat(st.left) || 0, Tp = parseFloat(st.top) || 0, sc = parseFloat(st.width) / 720;
  const cw = cont.clientWidth, ch = cont.clientHeight;
  let ex = 0, ey = 0;
  MUR.forEach(([u, v], i) => {
    const X = (m[0] * u + m[2] * v + m[4]) * sc + L, Y = (m[1] * u + m[3] * v + m[5]) * sc + Tp;
    const qx = (q[i][0] + 1) / 2 * cw, qy = (1 - q[i][1]) / 2 * ch;
    ex += (qx - X) / 4; ey += (qy - Y) / 4;
  });
  E.push([ex, ey]);
}
const mean = a => a.reduce((p, q) => p + q, 0) / a.length;
const sd = a => { const m = mean(a); return Math.sqrt(mean(a.map(v => (v - m) ** 2))); };
const ex = E.map(e => e[0]), ey = E.map(e => e[1]);
const step = E.slice(1).map((e, i) => Math.hypot(e[0] - E[i][0], e[1] - E[i][1]));
const errs = E.map(e => Math.hypot(...e)).sort((a, b) => a - b), pc = (a, p) => +a[Math.floor(a.length * p)].toFixed(1);
const st2 = step.slice().sort((a, b) => a - b);
window.__E = E; return ({ badIds: window.__badIds || 0, series: E.map(e => Math.round(Math.hypot(...e))).join(" "), errP50: pc(errs, .5), errP90: pc(errs, .9), errP98: pc(errs, .98), stepP50: pc(st2, .5), stepP90: pc(st2, .9), flow: !location.search.includes('noflow'), samples: E.length, screenW: cont.clientWidth, offsetPx: +Math.hypot(mean(ex), mean(ey)).toFixed(1),
   wobbleSdPx: +Math.hypot(sd(ex), sd(ey)).toFixed(2), stepJitterMedianPx: +step.sort((a, b) => a - b)[step.length >> 1].toFixed(2),
   maxErrPx: +Math.max(...E.map(e => Math.hypot(...e))).toFixed(1), lock: window.__lock && window.__lock.stats })
