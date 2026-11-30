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
  for (let k = 0; k < 16; k++) { g.fillStyle = (id >> k) & 1 ? '#fff' : '#000'; g.fillRect(k * 14, 0, 14, 14); }
  T.set(id, m);
}
setInterval(draw, 16);
navigator.mediaDevices.getUserMedia = async () => c.captureStream(60);
document.getElementById('go').click();
await new Promise(r => setTimeout(r, 1500));
for (let i = 0; i < 80 && !window.__anchors.some(a => a.visible); i++) await new Promise(r => setTimeout(r, 100));
await new Promise(r => setTimeout(r, 600));
return 'SHOT';
