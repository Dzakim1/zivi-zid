// Start-up timing: how long from the page opening until "Gledaj mural" can be pressed, and from the press until the
// camera picture / the mural are on screen, plus how long the screen is black in between.
// Camera = tools/footage/day1.mp4 (as footagetest.js). Wait: ?wait=<s> after the button is enabled before pressing
// (a person reading the start screen), default 3.
const QS = new URLSearchParams(location.search), WAIT = +(QS.get('wait') ?? 3);
const T0 = performance.timeOrigin, now = () => +(performance.now() / 1000).toFixed(2);
const go = document.getElementById('go');
for (let i = 0; i < 400 && go.disabled; i++) await new Promise(r => setTimeout(r, 50));
const enabled = now();
const v = document.createElement('video'); v.src = URL.createObjectURL(await (await fetch('tools/footage/day1.mp4')).blob());   // whole file first: not part of the timing
 v.muted = true; v.loop = true; v.playsInline = true;
await new Promise(r => v.addEventListener('loadeddata', r, { once: true }));
navigator.mediaDevices.getUserMedia = async () => { await v.play(); return v.captureStream(); };
await new Promise(r => setTimeout(r, WAIT * 1000));
const start = document.getElementById('start');
const clicked = now(); go.click();
let startGone = null, camOn = null, mural = null, black = 0, last = now();
while (now() - clicked < 30) {
  await new Promise(r => requestAnimationFrame(r));
  const t = now(), gone = getComputedStyle(start).display === 'none' || +getComputedStyle(start).opacity < 0.05;
  const cam = [...document.querySelectorAll('#ar canvas')].find(x => x.style.zIndex === '-1');
  const vid = document.querySelector('#ar video');
  const camVisible = !!cam || (vid && vid.readyState >= 2 && vid.style.opacity !== '0');
  if (gone && startGone === null) startGone = t;
  if (camVisible && camOn === null) camOn = t;
  if (gone && !camVisible) black += t - last;
  if (window.__shown && mural === null) { mural = t; break; }
  last = t;
}
const r = x => x === null ? null : +(x - clicked).toFixed(2);
return { buttonReady: enabled, startScreenGone: r(startGone), cameraOn: r(camOn), muralOn: r(mural), blackSec: +black.toFixed(2) };
