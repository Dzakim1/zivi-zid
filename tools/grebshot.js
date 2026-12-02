// greb screenshot: footagetest.js camera, then a scratched strip (window.__scratchTest) and a screenshot
const QS = new URLSearchParams(location.search);
const src = await (await fetch('tools/footagetest.js')).text();
await (new Function('return (async () => {' + src.replace("if (QS.has('shot')) return 'SHOT';", "window.__scratchTest(); await new Promise(r => setTimeout(r, 1500)); return 'SHOT';") + '})()'))();
return 'SHOT';
