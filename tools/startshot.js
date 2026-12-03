// start screen poster at full device resolution (for checking the figure's edges)
await new Promise(r => setTimeout(r, 3500));
return document.getElementById('startBg').toDataURL('image/jpeg', 0.95);
