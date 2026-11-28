// Screenshot the explainer picture: NODE_PATH=$(npm root -g) node demos/explainer/shot.js [scale] [out.png] [dark]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const scale = Number(process.argv[2] || 2);
  const out = process.argv[3] || path.join(__dirname, 'explainer.png');
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1640, height: 1400 }, deviceScaleFactor: scale,
                              colorScheme: process.argv[4] === 'dark' ? 'dark' : 'light' });
  await p.goto('file://' + path.join(__dirname, 'index.html'));
  await p.waitForTimeout(2500);
  const fonts = await p.evaluate(() => document.fonts.check('16px Archivo'));
  await p.locator('#picture svg').screenshot({ path: out });
  console.log('wrote', out, 'archivo loaded:', fonts);
  await b.close();
})();
