import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';

const base = process.env.HELIOMIND_UI_URL ?? 'http://127.0.0.1:5173';
const assets = fileURLToPath(new URL('../../docs/assets/', import.meta.url));
await mkdir(assets, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome' });
const measurements = [];
try {
  for (const [device, width, height] of [
    ['desktop', 1440, 1000],
    ['tablet', 768, 1024],
  ]) {
    const context = await browser.newContext({
      viewport: { width, height },
      reducedMotion: device === 'tablet' ? 'reduce' : 'no-preference',
    });
    let siteId;
    try {
      await context.route('**/*', (route) =>
        route
          .request()
          .url()
          .startsWith(base + '/')
          ? route.continue()
          : route.abort(),
      );
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', (error) => errors.push(error.message));
      await page.goto(base + '/setup');
      await page.getByRole('button', { name: /Household.*Karachi/ }).click();
      for (let i = 0; i < 5; i++)
        await page.getByRole('button', { name: 'Next', exact: true }).click();
      await page.getByLabel('Plan date').fill('2026-06-15');
      const site = page.waitForResponse(
        (response) =>
          response.url().endsWith('/api/sites') && response.request().method() === 'POST',
      );
      const compare = page.waitForResponse(
        (response) =>
          response.url().endsWith('/api/compare') && response.request().method() === 'POST',
      );
      await page.getByRole('button', { name: 'Run comparison' }).click();
      const saved = await site;
      assert.equal(saved.status(), 201);
      siteId = (await saved.json()).site.id;
      const returned = await compare;
      assert.equal(returned.status(), 200);
      const result = await returned.json();
      assert.equal(Object.keys(result.results).length, 4);
      assert(
        Object.values(result.results).every((strategy) => strategy.plan.intervals.length === 96),
      );
      await page.getByRole('link', { name: 'Open dashboard' }).click();
      await page.getByText('Gross-bill savings', { exact: true }).waitFor();
      assert.equal(await page.getByText(/perfect-foresight weather/).count(), 1);
      const baseline = result.results.baseline;
      const optimizer = result.results.optimizer;
      const amount = new Intl.NumberFormat('en', { maximumFractionDigits: 2 }).format(
        baseline.gross_bill - optimizer.gross_bill,
      );
      assert((await page.locator('.stat-value').first().textContent()).includes(amount));
      async function audit() {
        await page.evaluate(() => document.fonts.ready);
        await page.waitForFunction(
          () => document.querySelector('main [data-reduced-motion]')?.style.opacity === '1',
        );
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        const scan = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
          .analyze();
        assert.deepEqual(
          scan.violations.map((issue) => [issue.id, issue.nodes.map((node) => node.target)]),
          [],
        );
      }
      await audit();
      await page.screenshot({ path: assets + 'm10-dashboard-' + device + '.png', fullPage: true });
      const start = performance.now();
      await page.getByRole('link', { name: 'Explore timeline' }).click();
      await page.locator('.recharts-area-area').first().waitFor();
      await page.evaluate(
        () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
      );
      const timelineMs = performance.now() - start;
      const slider = page.getByRole('slider', { name: /Interval/ });
      await slider.focus();
      await page.keyboard.press('ArrowRight');
      assert.equal(await slider.inputValue(), '1');
      const expected = optimizer.plan.intervals[1];
      assert(
        (
          await page.getByRole('region', { name: 'Optimizer decision explainer' }).innerText()
        ).includes(expected.reason_code),
      );
      const plot = await page.locator('.analysis-plot').first().boundingBox();
      assert(plot);
      await page
        .locator('.analysis-plot')
        .first()
        .click({ position: { x: 44 + (plot.width - 62) * 0.5, y: 60 } });
      assert.equal(await slider.inputValue(), '48');
      await page.getByLabel('Chart view').selectOption('side');
      await page.getByRole('region', { name: 'Baseline decision explainer' }).waitFor();
      await page.getByLabel('Chart view').selectOption('overlay');
      await page.getByRole('heading', { name: 'Optimizer with Baseline' }).waitFor();
      const scrubMs = [];
      for (let i = 0; i < 12; i++) {
        const delta = await page.evaluate(async () => {
          const input = document.querySelector('#interval-scrubber');
          const time = performance.now();
          const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
          setter.call(input, String(Number(input.value) + 1));
          input.dispatchEvent(new Event('input', { bubbles: true }));
          await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          return performance.now() - time;
        });
        scrubMs.push(delta);
      }
      assert.equal(await slider.inputValue(), '60');
      await audit();
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
      await page.screenshot({ path: assets + 'm10-timeline-' + device + '.png', fullPage: true });
      for (const [id, key] of [
        ['comfort-heatmap', 'heatmap'],
        ['appliance-breakdown', 'breakdown'],
      ]) {
        const bounds = await page.locator('#' + id).boundingBox();
        assert(bounds);
        await page.screenshot({
          path: assets + 'm10-' + key + '-' + device + '.png',
          fullPage: true,
          clip: bounds,
        });
      }
      const modeResponse = page.waitForResponse(
        (response) =>
          response.url().endsWith('/api/compare') && response.request().method() === 'POST',
      );
      await page.getByLabel('Decision mode').selectOption('eco');
      await page.getByText('Loading simulated comparison…', { exact: true }).waitFor();
      const eco = await modeResponse;
      assert.equal(eco.status(), 200);
      assert.equal((await eco.json()).metadata.mode, 'eco');
      assert.deepEqual(eco.request().postDataJSON().weather, result.inputs.weather);
      await page.locator('.recharts-area-area').first().waitFor();
      await page.getByRole('link', { name: 'Command Center', exact: true }).click();
      await page.getByText('Gross-bill savings', { exact: true }).waitFor();
      assert.equal(await page.getByLabel('Decision mode').inputValue(), 'eco');
      assert.deepEqual(errors, []);
      scrubMs.sort((a, b) => a - b);
      measurements.push({
        device,
        width,
        height,
        timelineMs,
        scrubMedianMs: (scrubMs[5] + scrubMs[6]) / 2,
        scrubWorstMs: scrubMs.at(-1),
      });
      console.log(measurements.at(-1));
    } finally {
      if (siteId)
        assert.equal(
          (
            await context.request.delete(base + '/api/sites/' + encodeURIComponent(siteId))
          ).status(),
          200,
        );
      await context.close();
    }
  }
  await writeFile(assets + 'm10-measurements.json', JSON.stringify(measurements, null, 2) + '\n');
} finally {
  await browser.close();
}
