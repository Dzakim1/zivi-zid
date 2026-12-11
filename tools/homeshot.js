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
await new Promise(r => setTimeout(r, +(QS.get('wait') || 6000)));
return 'SHOT';
