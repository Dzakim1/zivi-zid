for (let i = 0; i < 600 && !window.__done; i++) await new Promise(r => setTimeout(r, 500)); return document.getElementById('s').textContent;
