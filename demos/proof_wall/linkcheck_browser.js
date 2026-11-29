// Opens the two Kohesio signal pages (rows m022, m065) in a real browser under three time zones and prints the start-date line.
// Run: NODE_PATH=$(npm root -g) node demos/proof_wall/linkcheck_browser.js
const { chromium } = require('playwright');
(async () => {
  const proxy = process.env.HTTPS_PROXY || process.env.https_proxy;
  const b = await chromium.launch(proxy ? { proxy: { server: proxy } } : {});
  for (const tz of ['Europe/Helsinki', 'UTC', 'America/New_York']) {
    for (const u of ['https://kohesio.ec.europa.eu/fr/projets/Q7356398', 'https://kohesio.ec.europa.eu/en/projects/Q7379063']) {
      const c = await b.newContext({ timezoneId: tz, ignoreHTTPSErrors: false });
      const p = await c.newPage();
      try {
        await p.goto(u, { timeout: 25000, waitUntil: 'domcontentloaded' });
        await p.waitForTimeout(5000);
        const t = await p.evaluate(() => document.body.innerText);
        const m = t.match(/(Date de début|Start date)\s*:?\s*[^\n]*/);
        console.log(tz, u.slice(-8), m ? m[0] : 'no date line; ' + t.length + ' chars');
      } catch (e) { console.log(tz, u.slice(-8), 'ERR', String(e).slice(0, 150)); }
      await c.close();
    }
  }
  await b.close();
})();
