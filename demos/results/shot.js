const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const src = fs.readFileSync('/home/user/clauded-vision-viran/demos/results/index.html', 'utf8');
  const html = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0;font:14px system-ui}img{max-width:100%}</style></head><body>' + src + '</body></html>';
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 });
  const p = await ctx.newPage();
  const errs = []; p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e)));
  await p.setContent(html, { waitUntil: 'networkidle' });
  await p.waitForTimeout(600);
  const out = '/home/user/clauded-vision-viran/demos/results/';
  const ids = ['how', 'noodi', 'window', 'grant', 'poland', 'visible', 'ledger', 'misses'];
  let i = 0;
  for (const id of ids) { await p.locator('#' + id).screenshot({ path: out + String(i).padStart(2, '0') + '_' + id + '.png' }); i++; }
  const ov = await p.evaluate(() => Array.from(document.querySelectorAll('.sheet')).map(c => [c.id, c.scrollHeight > c.clientHeight + 2, Math.round(c.getBoundingClientRect().width), Math.round(c.getBoundingClientRect().height)]));
  console.log(JSON.stringify(ov)); console.log('errors', errs.length, errs.slice(0, 3));
  // small contact sheet for one look
  await p.setViewportSize({ width: 1280, height: 900 });
  await p.screenshot({ path: '/tmp/claude-0/-home-user-clauded-vision-viran/3827b973-a074-5b95-ad93-418a7cbf3f55/scratchpad/full.png', fullPage: true });
  const ph = await b.newContext({ viewport: { width: 400, height: 800 }, deviceScaleFactor: 1 }); const q = await ph.newPage(); await q.setContent(html, { waitUntil: 'networkidle' });
  console.log('phone overflow', await q.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1));
  await b.close();
})();
