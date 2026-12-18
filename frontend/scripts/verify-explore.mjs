import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';

const origin = process.env.HELIOMIND_UI_URL ?? 'http://127.0.0.1:5173';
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
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', (error) => errors.push(error.message));
      await context.route('**/*', (route) =>
        route
          .request()
          .url()
          .startsWith(origin + '/')
          ? route.continue()
          : route.abort(),
      );
      const pending = (path) =>
        page.waitForResponse(
          (response) => response.url().endsWith(path) && response.request().method() === 'POST',
          { timeout: 120000 },
        );
      await page.goto(origin + '/setup');
      await page.getByRole('button', { name: /Household.*Karachi/ }).click();
      for (let i = 0; i < 5; i++)
        await page.getByRole('button', { name: 'Next', exact: true }).click();
      await page.getByLabel('Plan date').fill('2026-06-15');
      const created = pending('/api/sites');
      await page.getByRole('button', { name: 'Run comparison' }).click();
      const saved = await created;
      assert.equal(saved.status(), 201);
      siteId = (await saved.json()).site.id;
      await page.getByRole('link', { name: 'Open dashboard' }).click();
      await page.getByText('Gross-bill savings', { exact: true }).waitFor();
      async function capture(view) {
        await page.evaluate(() => document.fonts.ready);
        await page.waitForFunction(
          () => document.querySelector('main [data-reduced-motion]')?.style.opacity === '1',
        );
        await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
        assert(
          await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
          view + ' horizontal overflow',
        );
        const scan = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
          .analyze();
        assert.deepEqual(
          scan.violations.map((issue) => [issue.id, issue.nodes.map((node) => node.target)]),
          [],
        );
        await page.screenshot({ path: assets + `m11-${view}-${device}.png`, fullPage: true });
      }
      async function measured(response, ready, start) {
        const received = await response;
        const status = received.status();
        assert.equal(status, 200, await received.text());
        const streaming = received.url().endsWith('/api/advisor/stream');
        const data = streaming
          ? JSON.parse((await received.text()).trim().split('\n').at(-1))
          : await received.json();
        assert.equal(data.metadata.assumptions_version, streaming ? 'M12-v1' : 'M11-v1');
        assert(
          data.metadata.simulated && data.metadata.perfect_foresight && data.assumptions.length,
        );
        await ready.waitFor({ timeout: 120000 });
        await page.waitForFunction(() => !document.querySelector('.previous-result'));
        const timing = await received.request().timing();
        return { data, httpMs: timing.responseEnd, uiMs: performance.now() - start };
      }
      await page.getByRole('link', { name: 'What-If Lab', exact: true }).click();
      await page.getByRole('heading', { name: 'Baseline', exact: true }).waitFor();
      await page.getByRole('slider', { name: 'Solar capacity', exact: true }).focus();
      const first = pending('/api/whatif');
      const begin = performance.now();
      await page.keyboard.press('ArrowRight');
      const opt = await measured(
        first,
        page.getByRole('heading', { name: 'Optimizer', exact: true }),
        begin,
      );
      assert(!opt.data.cache_hit);
      assert.equal(
        opt.data.deltas.optimizer.gross_bill,
        opt.data.results.optimizer.gross_bill - opt.data.original.optimizer.gross_bill,
      );
      const second = pending('/api/whatif');
      const startRules = performance.now();
      await page.getByLabel('Strategy to rerun').selectOption('rules');
      const rules = await measured(
        second,
        page.getByRole('heading', { name: 'Rules', exact: true }),
        startRules,
      );
      const cached = pending('/api/whatif');
      const startCached = performance.now();
      await page.getByLabel('Strategy to rerun').selectOption('optimizer');
      const hit = await measured(
        cached,
        page.getByRole('heading', { name: 'Optimizer', exact: true }),
        startCached,
      );
      assert(hit.data.cache_hit);
      await capture('whatif');
      const outageResponse = pending('/api/resilience');
      const startOutage = performance.now();
      await page.getByRole('link', { name: 'Resilience Simulator', exact: true }).click();
      const outage = await measured(
        outageResponse,
        page.getByRole('heading', { name: 'Outage timeline' }),
        startOutage,
      );
      assert(outage.data.critical_and_cooling.survival_hours <= outage.data.simulated_hours);
      await page.getByLabel('Timeline load level').selectOption('critical_only');
      await page.getByText('Read all outage samples').click();
      assert(await page.getByRole('table').isVisible());
      await page.getByText('Read all outage samples').click();
      await page.getByLabel('Timeline load level').selectOption('critical_and_cooling');
      const countdown = page.getByRole('slider', { name: 'Inspect elapsed outage time' });
      await countdown.focus();
      await page.keyboard.press('ArrowRight');
      assert.equal(await countdown.inputValue(), '0.25');
      await capture('resilience');
      await page.getByRole('link', { name: 'Investment Advisor', exact: true }).click();
      await page.getByLabel(/Installed solar/).waitFor();
      const adviceResponse = pending('/api/advisor/stream');
      const startAdvice = performance.now();
      await page.getByRole('button', { name: 'Estimate payback' }).click();
      const advice = await measured(
        adviceResponse,
        page.getByRole('heading', { name: 'Options ranked by discounted payback' }),
        startAdvice,
      );
      assert.equal(advice.data.options.length, 3);
      assert(advice.data.options.every((option) => option.days.length === 4));
      await capture('advisor');
      assert.deepEqual(errors, []);
      const record = {
        device,
        optimizer: { httpMs: opt.httpMs, uiMs: opt.uiMs },
        rules: { httpMs: rules.httpMs, uiMs: rules.uiMs },
        cache: { httpMs: hit.httpMs, uiMs: hit.uiMs },
        resilience: { httpMs: outage.httpMs, uiMs: outage.uiMs },
        advisor: {
          httpMs: advice.httpMs,
          uiMs: advice.uiMs,
          serverSeconds: advice.data.elapsed_seconds,
        },
        advisorOptions: advice.data.options.map((option) => ({
          upgrade: option.upgrade,
          investment: option.investment,
          annual_savings: option.annual_savings,
          discounted_payback_years: option.discounted_payback_years,
          payback_status: option.payback_status,
        })),
        outage: {
          hours: outage.data.simulated_hours,
          critical: outage.data.critical_only.survival_hours,
          cooling: outage.data.critical_and_cooling.survival_hours,
          coolingFailure: outage.data.critical_and_cooling.failure_at,
          coolingReasons: outage.data.critical_and_cooling.reason_codes,
        },
      };
      measurements.push(record);
      console.log(record);
    } finally {
      if (siteId)
        assert.equal(
          (
            await context.request.delete(origin + '/api/sites/' + encodeURIComponent(siteId))
          ).status(),
          200,
        );
      await context.close();
    }
  }
  await writeFile(assets + 'm11-measurements.json', JSON.stringify(measurements, null, 2) + '\n');
} finally {
  await browser.close();
}
