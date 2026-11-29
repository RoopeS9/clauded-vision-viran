// NODE_PATH=$(npm root -g) node demos/explainer_grant/shot.js [scale] [out.png] [dark]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const scale = Number(process.argv[2] || 2);
  const out = process.argv[3] || path.join(__dirname, 'explainer_grant.png');
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1640, height: 1400 }, deviceScaleFactor: scale,
                              colorScheme: process.argv[4] === 'dark' ? 'dark' : 'light' });
  await p.goto('file://' + path.join(__dirname, 'index.html'));
  await p.waitForTimeout(2500);
  await p.locator('#picture svg').screenshot({ path: out });
  const sw = await p.evaluate(() => document.documentElement.scrollWidth);
  console.log('wrote', out, 'scrollWidth', sw);
  await b.close();
})();
