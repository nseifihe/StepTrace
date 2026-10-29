// Render steptrace-ui.html to a vector PDF (page sized to the content) and a 2x PNG.
// Usage: node render.js [input.html] [output-basename]
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const input = path.resolve(process.argv[2] || 'steptrace-ui.html');
  const out = process.argv[3] || 'steptrace-ui';

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2 });
  await page.goto('file://' + input);
  await page.evaluate(() => document.fonts.ready);

  const { w, h } = await page.evaluate(() => ({
    w: document.body.offsetWidth, h: document.body.offsetHeight,
  }));
  await page.setViewportSize({ width: w, height: h });

  await page.screenshot({ path: out + '.png', fullPage: true });
  await page.pdf({
    path: out + '.pdf',
    width: w + 'px', height: h + 'px',
    printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 },
    pageRanges: '1',
  });
  await browser.close();
  console.log(`rendered ${w}x${h}px -> ${out}.pdf, ${out}.png`);
})();
