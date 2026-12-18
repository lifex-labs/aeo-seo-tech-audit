// Runs Lighthouse on one page and saves the result as JSON.
// Usage: node lighthouse.mjs <options as JSON> <page address> <output.json>
import { writeFileSync } from 'node:fs';
import { launch } from 'chrome-launcher';
import lighthouse from 'lighthouse';

const [optionsJson, page, output] = process.argv.slice(2);
const options = JSON.parse(optionsJson);

const chrome = await launch({ chromePath: options.chrome, chromeFlags: options.flags, logLevel: 'silent' });
try {
  const result = await lighthouse(page, {
    port: chrome.port,
    output: 'json',
    logLevel: 'error',
    onlyCategories: ['performance', 'accessibility', 'best-practices', 'seo'],
    maxWaitForLoad: 45000,
  });
  writeFileSync(output, result.report);
} finally {
  chrome.kill();
}
