// How fast the page runs on replayed footage: screen frames (rAF) and analysed camera frames per second
const QS = new URLSearchParams(location.search);
for (let i = 0; i < 200 && (document.getElementById('go')?.disabled ?? true); i++) await new Promise(r => setTimeout(r, 250));
const v = document.createElement('video'); v.src = 'tools/footage/' + (QS.get('footage') || 'day1') + '.mp4'; v.muted = true; v.loop = true;
await new Promise(r => v.addEventListener('loadeddata', r, { once: true }));
navigator.mediaDevices.getUserMedia = async () => { v.playbackRate = 0.35; await v.play(); return v.captureStream(); };
const t0 = performance.now(); document.getElementById('go').click();
for (let i = 0; i < 200 && !window.__arStarted; i++) await new Promise(r => setTimeout(r, 50));
const tStart = performance.now() - t0;
let shownAt = null; for (let i = 0; i < 400 && !(window.__shown ?? window.__anchors.some(a => a.visible)); i++) await new Promise(r => setTimeout(r, 25));
shownAt = performance.now() - t0;
let raf = 0; const f0 = window.__lock ? window.__lock.stats.frames : 0, t1 = performance.now();
while (performance.now() - t1 < 15000) { await new Promise(r => requestAnimationFrame(r)); raf++; }
const sec = (performance.now() - t1) / 1000;
return { startMs: Math.round(tStart), firstShownMs: Math.round(shownAt), screenFps: +(raf / sec).toFixed(1), analysedFps: +(((window.__lock ? window.__lock.stats.frames : 0) - f0) / sec).toFixed(1), ms: window.__lock && window.__lock.stats.ms };
