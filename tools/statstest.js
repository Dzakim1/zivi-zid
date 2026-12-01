const before = (window.__statLog || []).slice();
// start AR with the fake camera (same as shaketest, short)
const img = new Image(); img.src = 'wall_full.jpg'; await img.decode();
const c = document.createElement('canvas'); c.width = 720; c.height = 1280; const g = c.getContext('2d');
setInterval(() => { g.drawImage(img, 0, 0, 720, 1280); }, 16);
navigator.mediaDevices.getUserMedia = async () => c.captureStream(30);
for (let i = 0; i < 40 && document.getElementById('go').disabled; i++) await new Promise(r => setTimeout(r, 250));
document.getElementById('go').click();
for (let i = 0; i < 60 && !window.__anchors.some(a => a.visible); i++) await new Promise(r => setTimeout(r, 250));
await new Promise(r => setTimeout(r, 500));
document.getElementById('rec').click(); await new Promise(r => setTimeout(r, 1200)); document.getElementById('rec').click();
await new Promise(r => setTimeout(r, 800));
const gcScript = !!document.querySelector('script[src*="gc.zgo.at"]');
return { gcScript, gcLoaded: !!(window.goatcounter && window.goatcounter.count), before, log: window.__statLog };
