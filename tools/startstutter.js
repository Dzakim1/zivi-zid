// Long frames (screen hitches) in the first seconds after "Pokreni kameru", relative to when the mural first shows
const QS = new URLSearchParams(location.search);
for (let i = 0; i < 200 && (document.getElementById('go')?.disabled ?? true); i++) await new Promise(r => setTimeout(r, 250));
const v = document.createElement('video'); v.src = 'tools/footage/' + (QS.get('footage') || 'day1') + '.mp4'; v.muted = true; v.loop = true;
await new Promise(r => v.addEventListener('loadeddata', r, { once: true }));
navigator.mediaDevices.getUserMedia = async () => { await v.play(); return v.captureStream(); };
const t0 = performance.now(); document.getElementById('go').click();
let started = null, shown = null, last = performance.now(); const long = [];
while (performance.now() - t0 < +(QS.get('secs') || 10) * 1000) {
  await new Promise(r => requestAnimationFrame(r));
  const now = performance.now(), dt = now - last; last = now;
  if (started === null && window.__arStarted) started = now - t0;
  if (shown === null && (window.__shown ?? (window.__anchors && window.__anchors.some(a => a.visible)))) shown = now - t0;
  if (dt > 45) long.push([Math.round(now - t0), Math.round(dt)]);
}
return { started: Math.round(started), shown: Math.round(shown), long };
