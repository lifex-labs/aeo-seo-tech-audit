// Prints a page with headless Chrome.
// Usage: node pdf.mjs <options as JSON> pdf <input.html> <output.pdf>
//        node pdf.mjs <options as JSON> dom <url>
import puppeteer from 'puppeteer-core';

const [optionsJson, mode, source, output] = process.argv.slice(2);
const options = JSON.parse(optionsJson);
const limitMs = mode === 'dom' ? 60000 : 150000;

const browser = await puppeteer.launch({
  executablePath: options.chrome,
  headless: true,
  args: options.flags,
  timeout: 60000,
});

// Never leave Chrome running if a page hangs.
const killTimer = setTimeout(() => {
  try {
    browser.process()?.kill('SIGKILL');
  } catch {}
  process.exit(3);
}, limitMs);

try {
  const page = await browser.newPage();
  if (mode === 'dom') {
    await page.setUserAgent('Mozilla/5.0 (compatible; GetXEOTechAuditBot/1.0)');
    await page.goto(source, { waitUntil: 'networkidle2', timeout: 45000 }).catch(() => {});
    process.stdout.write(await page.content());
  } else {
    await page.goto('file://' + source, { waitUntil: 'load', timeout: 60000 });
    await page.evaluate(() => document.fonts.ready);
    await page.pdf({ path: output, format: 'A4', printBackground: true, preferCSSPageSize: true });
  }
} finally {
  clearTimeout(killTimer);
  await browser.close().catch(() => {});
}
