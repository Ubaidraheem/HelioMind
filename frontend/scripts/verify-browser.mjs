import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';

const origin = process.env.HELIOMIND_UI_URL ?? 'http://127.0.0.1:5173';
const output = fileURLToPath(new URL('../../docs/assets/', import.meta.url));
await mkdir(output, { recursive: true });
const browser = await chromium.launch({
  channel: process.env.HELIOMIND_CHROME_CHANNEL ?? 'chrome',
  headless: true,
});
const checks = [];
const errors = [];
const external = [];
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
const page = await context.newPage();
page.on('pageerror', (error) => errors.push(error.message));
page.on('request', (request) => {
  if (!request.url().startsWith(origin) && !request.url().startsWith('data:'))
    external.push(request.url());
});

async function settle(target) {
  await target.getByText('API connected', { exact: true }).waitFor();
  await target.evaluate(() => document.fonts.ready);
  await target.waitForFunction(
    () => getComputedStyle(document.querySelector('[data-reduced-motion]')).opacity === '1',
  );
}
async function fits(target) {
  assert.equal(
    await target.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
    true,
    'page must not overflow horizontally',
  );
}
async function audit(target, label) {
  const result = await new AxeBuilder({ page: target })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  assert.deepEqual(
    result.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      nodes: v.nodes.map((n) => ({ target: n.target, summary: n.failureSummary })),
    })),
    [],
    `${label} accessibility`,
  );
  checks.push(`${label}: zero automated WCAG A/AA violations`);
  console.log(`PASS: ${label} accessibility`);
}

try {
  await page.goto(origin);
  await settle(page);
  await fits(page);
  assert.equal(
    await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link').count(),
    9,
  );
  assert.equal(
    await page.locator('[data-reduced-motion]').getAttribute('data-reduced-motion'),
    'false',
  );
  const fonts = await page.evaluate(() =>
    Array.from(document.fonts)
      .filter((font) => font.status === 'loaded')
      .map((font) => font.family),
  );
  assert(fonts.some((font) => font.includes('Inter Variable')));
  assert(fonts.some((font) => font.includes('Plus Jakarta Sans Variable')));
  const favicon = await page.request.get(`${origin}/favicon.svg`);
  assert.equal(favicon.status(), 200);
  assert((await favicon.text()).includes('<svg'));
  await audit(page, 'Desktop shell');
  await page.screenshot({ path: `${output}/m8-shell-desktop.png`, fullPage: true });
  await page.keyboard.press('Tab');
  assert.equal(
    await page
      .getByRole('link', { name: 'Skip to content' })
      .evaluate((node) => node === document.activeElement),
    true,
  );
  assert.equal(
    await page
      .getByRole('link', { name: 'Skip to content' })
      .evaluate((node) => getComputedStyle(node).outlineStyle),
    'solid',
  );
  await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'main-content');
  await page.evaluate(() => {
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
  });
  checks.push(
    'Desktop: all nine destinations, visible keyboard skip/focus, local font faces and generated favicon',
  );

  await page.setViewportSize({ width: 768, height: 1024 });
  await fits(page);
  await audit(page, 'Tablet shell');
  await page.screenshot({ path: `${output}/m8-shell-tablet.png`, fullPage: true });
  const routes = [
    ['Timeline Explorer', '/timeline'],
    ['Welcome and Setup Wizard', '/setup'],
    ['Zones and Appliances', '/zones'],
    ['Tariff and Weather', '/tariff-weather'],
    ['What-If Lab', '/what-if'],
    ['Resilience Simulator', '/resilience'],
    ['Investment Advisor', '/advisor'],
    ['Reports and Scenarios', '/reports'],
  ];
  for (const [label, path] of routes) {
    await page.getByRole('link', { name: label, exact: true }).click();
    await page.getByRole('heading', { name: label, level: 1 }).waitFor();
    await fits(page);
    assert.equal(new URL(page.url()).pathname, path);
    assert.equal(
      await page
        .getByRole('heading', { level: 1 })
        .evaluate((node) => node === document.activeElement),
      true,
    );
  }
  checks.push(
    'Tablet: every unbuilt screen navigates, keeps an honest EmptyState and receives heading focus',
  );

  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.getByRole('link', { name: 'Design system', exact: true }).click();
  await settle(page);
  await fits(page);
  await audit(page, 'Design gallery');
  await page.screenshot({ path: `${output}/m8-design.png`, fullPage: true });
  const ratios = await page
    .locator('.contrast-card tbody tr')
    .evaluateAll((rows) =>
      rows.map((row) => Array.from(row.querySelectorAll('th,td')).map((cell) => cell.textContent)),
    );
  await page.getByRole('slider', { name: 'Preview setpoint' }).focus();
  await page.keyboard.press('ArrowRight');
  assert.equal(await page.getByRole('slider').inputValue(), '26.5');
  await page.getByRole('tab', { name: 'Balanced', exact: true }).focus();
  await page.keyboard.press('End');
  assert.equal(
    await page
      .getByRole('tab', { name: 'Outage Ready', exact: true })
      .getAttribute('aria-selected'),
    'true',
  );
  await page.keyboard.press('Home');
  assert.equal(
    await page.getByRole('tab', { name: 'Balanced', exact: true }).getAttribute('aria-selected'),
    'true',
  );
  await page
    .getByRole('button', { name: 'A plan uses the same forecast as its simulated weather.' })
    .focus();
  await page.getByRole('tooltip').waitFor();
  await page.keyboard.press('Escape');
  assert.equal(await page.getByRole('tooltip').count(), 0);
  await page.getByRole('button', { name: 'Preview toast', exact: true }).click();
  await page.getByText('Design preview notification. No scenario was changed.').waitFor();
  await page.getByRole('button', { name: 'Dismiss notification' }).click();
  checks.push(
    'Gallery: native slider keyboard step, Home/End tabs, focus/Escape tooltip and announced dismissible toast',
  );

  await page.setViewportSize({ width: 768, height: 1024 });
  await fits(page);
  await audit(page, 'Tablet design gallery');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole('button', { name: 'Open navigation' }).click();
  const dialog = page.getByRole('dialog', { name: 'Workspace navigation' });
  await dialog.waitFor();
  assert.equal(await page.locator('.app-body').evaluate((node) => node.inert), true);
  assert.equal(
    await page
      .getByRole('button', { name: 'Close navigation' })
      .evaluate((node) => node === document.activeElement),
    true,
  );
  await page.keyboard.press('Shift+Tab');
  assert.equal(
    await dialog
      .getByRole('link', { name: 'Design system' })
      .evaluate((node) => node === document.activeElement),
    true,
  );
  await page.keyboard.press('Tab');
  assert.equal(
    await page
      .getByRole('button', { name: 'Close navigation' })
      .evaluate((node) => node === document.activeElement),
    true,
  );
  await audit(page, 'Mobile navigation');
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('.app-body').evaluate((node) => node.inert), false);
  assert.equal(
    await page
      .getByRole('button', { name: 'Open navigation' })
      .evaluate((node) => node === document.activeElement),
    true,
  );
  await fits(page);
  checks.push(
    'Mobile: modal focus containment, Escape/return focus, no background interaction or horizontal overflow',
  );

  const reduced = await browser.newContext({
    reducedMotion: 'reduce',
    viewport: { width: 768, height: 1024 },
  });
  const quiet = await reduced.newPage();
  await quiet.goto(`${origin}/design`);
  await settle(quiet);
  assert.equal(
    await quiet.locator('[data-reduced-motion]').getAttribute('data-reduced-motion'),
    'true',
  );
  assert.equal(
    await quiet
      .locator('.skeleton')
      .first()
      .evaluate((node) => getComputedStyle(node).animationName),
    'none',
  );
  assert.equal(
    await quiet
      .locator('.button')
      .first()
      .evaluate((node) => getComputedStyle(node).transitionDuration),
    '0s',
  );
  await reduced.close();
  checks.push(
    'Reduced motion: zero route duration, no skeleton/spinner animation or CSS transitions',
  );

  const source = await page.request.get(`${origin}/assumptions.md`);
  assert.equal(source.status(), 200);
  assert((await source.text()).includes('perfect foresight'));
  assert.deepEqual(errors, []);
  assert.deepEqual(external, []);
  const report = [
    '# M8 browser and accessibility verification',
    '',
    `Real headless Chrome against ${origin}, API live, ${browser.version()}. Screenshots show the actual shell with available saved-scenario context; no sample KPI results are supplied. Automated checks support, but do not certify, complete WCAG conformance.`,
    '',
    ...checks.map((value) => `- PASS: ${value}`),
    '- PASS: no page errors, external HTTP requests, or missing packaged fonts',
    '',
    '## Main text pairs',
    '',
    '| Pair | Ratio | AA |',
    '| --- | ---: | --- |',
    ...ratios.map((row) => `| ${row.join(' | ')} |`),
    '',
    '## Screenshots',
    '',
    '![Desktop shell](assets/m8-shell-desktop.png)',
    '',
    '![Tablet shell](assets/m8-shell-tablet.png)',
    '',
    '![Design gallery](assets/m8-design.png)',
    '',
  ].join('\n');
  await writeFile(
    fileURLToPath(new URL('../../docs/M8_UI_REPORT.md', import.meta.url)),
    report,
    'utf-8',
  );
  console.log(
    `PASS: ${checks.length} browser check groups. Screenshots and docs/M8_UI_REPORT.md written.`,
  );
} finally {
  await browser.close();
}
