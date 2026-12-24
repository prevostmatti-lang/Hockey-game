// node tools/unity_art/shoot.cjs <page> <sortie.png> : ouvre une page de dessin (serveur local sur 8080) et enregistre window.png
const { chromium } = require('playwright'), fs = require('fs');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage();
  p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => m.type() === 'error' && console.log(m.text()));
  await p.goto('http://localhost:8080/tools/unity_art/' + process.argv[2]); await p.waitForFunction(() => window.done, { timeout: 90000 });
  const all = await p.evaluate(() => (window.files ? window.files : { '': window.png }));
  for (const [k, v] of Object.entries(all)) { const f = k ? process.argv[3] + '/' + k : process.argv[3]; fs.writeFileSync(f, Buffer.from(v.split(',')[1], 'base64')); console.log(f, fs.statSync(f).size); }
  await b.close();
})();
