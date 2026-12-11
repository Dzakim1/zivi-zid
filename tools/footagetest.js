// Replays a plain camera video of the wall (tools/footage/<name>.mp4) into the page as if it were the phone camera.
// Each frame gets its video frame number stamped in black/white blocks (top-left) so we know which video frame
// is on screen; tools/footage_compare.py then checks the drawn mural against the true wall position.
const QS = new URLSearchParams(location.search);
// rate: the phone analyses ~every camera frame (~30/s, measured in his screen recordings); headless Chrome only
// ~11/s, so play the footage slower to give the tracker the same motion per analysed frame as on the phone
const NAME = QS.get('footage') || 'day1', RATE = +(QS.get('rate') || 1), SECONDS = +(QS.get('secs') || 34);
for (let i = 0; i < 200 && (document.getElementById('go')?.disabled ?? true); i++) await new Promise(r => setTimeout(r, 250));
const v = document.createElement('video'); v.preservesPitch = false; v.src = 'tools/footage/' + NAME + '.mp4'; v.muted = true; v.loop = true; v.playsInline = true;
await new Promise(r => v.addEventListener('loadeddata', r, { once: true }));
const c = document.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight; const g = c.getContext('2d');
const stream = c.captureStream(0), track = stream.getVideoTracks()[0];
const onFrame = (now, md) => {
  g.drawImage(v, 0, 0);
  const id = Math.round(md.mediaTime * 30) + 1;       // 0 = no frame
  for (let k = 0; k < 12; k++) { g.fillStyle = (id >> k) & 1 ? '#fff' : '#000'; g.fillRect(k * 12, 0, 12, 12); }
  track.requestFrame();
  v.requestVideoFrameCallback(onFrame);
};
v.requestVideoFrameCallback(onFrame);
navigator.mediaDevices.getUserMedia = async () => { v.playbackRate = RATE; await v.play(); return stream; };
document.getElementById('go').click();
for (let i = 0; i < 60 && !window.__arStarted; i++) await new Promise(r => setTimeout(r, 250));
const cont = document.getElementById('ar'), L = [];
let last = -1;
const t1 = performance.now(), passStart = v.currentTime;
while (performance.now() - t1 < SECONDS * 1000) {
  await new Promise(r => requestAnimationFrame(r));
  const cam = [...document.querySelectorAll('#ar canvas')].find(x => x.style.zIndex === '-1'); if (!cam) continue;
  const d = cam.getContext('2d').getImageData(0, 0, 144, 12).data;
  let id = 0; for (let k = 0; k < 12; k++) if (d[(6 * 144 + k * 12 + 6) * 4] > 128) id |= 1 << k;
  if (id === last || id === 0) continue; last = id;
  const st = document.querySelector('#ar video').style;
  L.push({ t: +((performance.now() - t1) / 1000).toFixed(3), f: id - 1, vis: window.__shown ?? window.__anchors.some(a => a.visible), mindar: window.__anchors.some(a => a.visible), which: window.__anchors.findIndex(a => a.visible),
           q: window.__muralQuad, raw: window.__rawQuad || null,
           box: [parseFloat(st.left) || 0, parseFloat(st.top) || 0, parseFloat(st.width), parseFloat(st.height)],
           cw: cont.clientWidth, ch: cont.clientHeight, camW: cam.width,
           chk: window.__lock && window.__lock.stats.check && { ...window.__lock.stats.check }, unseen: window.__lock && window.__lock.unseen,
           inl: window.__lock && window.__lock.stats.inliers, pts: window.__lock && window.__lock.stats.pts, fok: window.__lock && window.__lock.stats.flowOk, slip: window.__lock && window.__lock.slip, gap: window.__lock && window.__lock.gap, jump: window.__lock && window.__lock.jump, gl: window.__glitch, ds: window.__drawnSurf ? window.__drawnSurf() : undefined, lq: window.__lock && window.__lock.quad });
}
if (QS.has('shot')) return 'SHOT';
return JSON.stringify(L);
