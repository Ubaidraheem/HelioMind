import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const origin = process.env.HELIOMIND_UI_URL ?? 'http://127.0.0.1:5182';
const assets = fileURLToPath(new URL('../../docs/assets/', import.meta.url));
const output = fileURLToPath(new URL('../../output/pdf/', import.meta.url));
await mkdir(assets, { recursive: true });
await mkdir(output, { recursive: true });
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
      acceptDownloads: true,
    });
    try {
      const errors = [];
      const page = await context.newPage();
      page.setDefaultTimeout(120000);
      page.on('pageerror', (error) => errors.push(error.message));
      await context.route('**/*', (route) =>
        route
          .request()
          .url()
          .startsWith(origin + '/')
          ? route.continue()
          : route.abort(),
      );
      const start = performance.now();
      await page.goto(origin);
      const switcher = page.getByLabel('Recent scenarios');
      await page.getByText('Gross-bill savings', { exact: true }).waitFor();
      if (await switcher.locator('option[value="demo"]').count()) {
        await switcher.selectOption('demo');
        await page.getByText('Household · Offline demo', { exact: false }).first().waitFor();
      }
      const demoMs = performance.now() - start;
      assert.match(await page.locator('body').innerText(), /Offline demo/);
      const capture = async (name) => {
        await page.evaluate(() => document.fonts.ready);
        await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name);
        await page.screenshot({
          path: assets + 'm12-' + name + '-' + device + '.png',
          fullPage: true,
          animations: 'disabled',
        });
        console.log(device, name);
      };
      const request = (path, predicate = () => true) =>
        page.waitForResponse(
          (response) =>
            response.url().endsWith(path) &&
            response.request().method() === 'POST' &&
            predicate(response.request().postDataJSON()),
        );
      if (device === 'desktop') {
        const projection = request('/api/projections');
        await page.getByRole('button', { name: 'Run projections' }).click();
        const projectionResponse = await projection;
        assert.equal(projectionResponse.status(), 200, await projectionResponse.text());
        await page.getByText('Calendar month estimate', { exact: false }).first().waitFor();
      }
      await capture('dashboard');
      await page.getByRole('link', { name: 'Welcome and Setup Wizard', exact: true }).click();
      await page.getByRole('button', { name: /Household.*Karachi/ }).click();
      await capture('setup');
      for (let i = 0; i < 5; i++)
        await page.getByRole('button', { name: 'Next', exact: true }).click();
      await page.getByLabel('Plan date').fill('2026-06-15');
      await page.getByRole('button', { name: 'Run comparison' }).click();
      await page.getByRole('link', { name: 'Open dashboard' }).click();
      await page.getByText('Gross-bill savings', { exact: true }).waitFor();
      await page.getByRole('link', { name: 'Timeline Explorer', exact: true }).click();
      const scrubber = page.locator('#interval-scrubber');
      await scrubber.focus();
      await page.keyboard.press('ArrowRight');
      assert.equal(await scrubber.inputValue(), '1');
      assert.match(await page.locator('main code').first().innerText(), /[A-Z_]{3,}/);
      await capture('timeline');
      await page.getByRole('link', { name: 'Zones and Appliances', exact: true }).click();
      await page.locator('main h1').waitFor();
      await capture('zones');
      await page.getByRole('link', { name: 'Tariff and Weather', exact: true }).click();
      await page.locator('main h1').waitFor();
      await capture('tariff');
      await page.getByRole('link', { name: 'What-If Lab', exact: true }).click();
      await page.getByRole('heading', { name: 'Baseline', exact: true }).waitFor();
      await page.getByRole('slider', { name: 'Solar capacity', exact: true }).focus();
      const rules = request('/api/whatif', (body) => body.strategy === 'rules');
      await page.keyboard.down('ArrowRight');
      const rulesResponse = await rules;
      assert.equal(rulesResponse.status(), 200);
      await page.getByRole('heading', { name: 'Rules', exact: true }).waitFor();
      const optimizer = request('/api/whatif', (body) => body.strategy === 'optimizer');
      await page.keyboard.up('ArrowRight');
      const optimizerResponse = await optimizer;
      assert.equal(optimizerResponse.status(), 200);
      await page.getByRole('heading', { name: 'Optimizer', exact: true }).waitFor();
      await capture('whatif');
      await page.getByRole('link', { name: 'Resilience Simulator', exact: true }).click();
      await page.getByRole('heading', { name: 'Outage timeline' }).waitFor();
      await capture('resilience');
      await page.getByRole('link', { name: 'Investment Advisor', exact: true }).click();
      const run = page.getByRole('button', { name: /Estimate|Evaluate|Compare upgrades/ });
      const advisor = request('/api/advisor/stream');
      const advisorStart = performance.now();
      await run.click();
      await page.locator('.advisor-metrics').first().waitFor();
      const advisorFirstMs = performance.now() - advisorStart;
      await page.locator('.advisor-metrics').nth(2).waitFor();
      const advisorTotalMs = performance.now() - advisorStart;
      const advisorResponse = await advisor;
      const options = (await advisorResponse.text()).trim().split('\n').map(JSON.parse);
      assert.equal(options.at(-1).options.length, 3);
      if (!options.at(-1).cache_hit)
        assert.deepEqual(
          options.map((event) => event.options.length),
          [1, 2, 3],
        );
      const cacheStart = performance.now();
      const warm = request('/api/advisor/stream');
      await run.click();
      const warmResponse = await warm;
      const hit = JSON.parse((await warmResponse.text()).trim());
      assert(hit.cache_hit);
      const advisorWarmMs = performance.now() - cacheStart;
      await capture('advisor');
      await page.getByRole('link', { name: 'Reports and Scenarios', exact: true }).click();
      await page.getByRole('button', { name: 'Save scenario' }).waitFor();
      for (const label of ['Household ' + device + ' A', 'Household ' + device + ' B']) {
        await page.getByLabel('Scenario name').fill(label);
        const saved = request('/api/scenarios');
        await page.getByRole('button', { name: 'Save scenario' }).click();
        const response = await saved;
        assert.equal(response.status(), 201, await response.text());
        await page.getByRole('heading', { name: label }).waitFor();
      }
      assert.equal(await page.getByRole('table').count(), 2);
      for (const format of ['CSV', 'PDF']) {
        const pending = page.waitForEvent('download');
        await page.getByRole('button', { name: 'Export current ' + format }).click();
        const file = await pending;
        assert(
          file
            .suggestedFilename()
            .toLowerCase()
            .endsWith('.' + format.toLowerCase()),
        );
        if (format === 'PDF' && device === 'desktop')
          await file.saveAs(output + 'heliomind-household.pdf');
      }
      await capture('reports');
      assert.deepEqual(errors, []);
      measurements.push({
        device,
        width,
        height,
        demoMs,
        advisorFirstMs,
        advisorTotalMs,
        advisorWarmMs,
        advisorInitialCacheHit: options.at(-1).cache_hit,
        advisorServerSeconds: options.at(-1).elapsed_seconds,
        advisorOptions: options.at(-1).options.map((option) => ({
          upgrade: option.upgrade,
          investment: option.investment,
          annual_savings: option.annual_savings,
          simple_payback_years: option.simple_payback_years,
          discounted_payback_years: option.discounted_payback_years,
          payback_status: option.payback_status,
        })),
      });
      console.log(measurements.at(-1));
      await writeFile(
        assets + 'm12-measurements.json',
        JSON.stringify(measurements, null, 2) + '\n',
      );
    } finally {
      await context.close();
    }
  }
} finally {
  await browser.close();
}
