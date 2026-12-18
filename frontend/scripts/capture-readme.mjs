import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtemp, mkdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const root = fileURLToPath(new URL('../../', import.meta.url));
const origin = process.env.HELIOMIND_UI_URL ?? 'http://127.0.0.1:5173';
const scratch = await mkdtemp(join(tmpdir(), 'heliomind-capture-'));
const output = join(root, 'screenshots');
const browser = await chromium.launch({
  channel: process.env.HELIOMIND_CHROME_CHANNEL ?? 'chrome',
});
try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 2,
    colorScheme: 'light',
    reducedMotion: 'reduce',
  });
  await context.route('**/*', (route) =>
    route
      .request()
      .url()
      .startsWith(origin + '/')
      ? route.continue()
      : route.abort(),
  );
  const page = await context.newPage();
  page.setDefaultTimeout(120000);
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const nav = (name) => page.getByRole('link', { name, exact: true }).click();
  const heading = (name) => page.getByRole('heading', { name, exact: true });
  const card = (name) =>
    heading(name).locator('xpath=ancestor::*[contains(@class,"analysis-card")][1]');
  const pending = (path) =>
    page.waitForResponse((r) => r.url().endsWith(path) && r.request().method() === 'POST');
  async function capture(name, section, lastPanel) {
    await page.evaluate(async () => {
      await document.fonts.ready;
      document.activeElement?.blur();
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    });
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name);
    const style =
      'vite-error-overlay, [aria-label="Notifications"] { display:none !important; } * { scrollbar-width:none !important; } *::-webkit-scrollbar { display:none !important; }';
    const options = {
      path: join(scratch, name + '.png'),
      animations: 'disabled',
      caret: 'hide',
      style,
    };
    if (section) {
      const sticky = await page.addStyleTag({
        content: '.topbar { position: relative !important; top: auto !important; }',
      });
      try {
        await section.screenshot(options);
      } finally {
        await sticky.evaluate((element) => element.remove());
      }
    } else {
      await page.evaluate(() => window.scrollTo(0, 0));
      if (lastPanel) {
        const rect = await lastPanel.boundingBox();
        assert(rect, name + ' has no ending panel');
        await page.screenshot({
          ...options,
          fullPage: true,
          clip: {
            x: 0,
            y: 0,
            width: page.viewportSize().width,
            height: Math.ceil(rect.y + rect.height + 12),
          },
        });
      } else await page.screenshot(options);
    }
    console.log('Captured', name);
  }
  await page.goto(origin);
  await page.getByText('Gross-bill savings', { exact: true }).waitFor();
  const recent = page.getByLabel('Recent scenarios');
  if (await recent.locator('option[value="demo"]').count()) await recent.selectOption('demo');
  await page
    .getByText(/· Offline demo/)
    .first()
    .waitFor();
  const demoResponse = await context.request.get(origin + '/api/demo');
  assert(demoResponse.ok());
  const demo = await demoResponse.json();
  assert.equal(demo.metadata.seed, 42);
  assert.equal(demo.metadata.weather_source, 'synthetic');
  await capture('ControlCenter', null, card('Bill and battery inventory'));
  await heading('Alerts center').waitFor();
  await capture('Alerts', card('Alerts center'));

  await nav('Timeline Explorer');
  await page.getByLabel('Strategy', { exact: true }).selectOption('rules');
  const intervals = demo.results.rules.plan.intervals;
  const preCooling = intervals.findIndex(
    (row) => row.reason_code.includes('PRECOOL') && row.solar_potential_kw > 0,
  );
  assert(preCooling >= 0, 'The demo should contain solar pre-cooling');
  const scrubber = page.locator('#interval-scrubber');
  await scrubber.focus();
  await page.keyboard.press('Home');
  for (let i = 0; i < preCooling; i++) await page.keyboard.press('ArrowRight');
  await page.getByText(intervals[preCooling].reason_code, { exact: true }).first().waitFor();
  await page.locator('.recharts-area-area').first().waitFor();
  await capture('TimelineExplorer', null, page.locator('.timeline-chart-card'));
  await capture('ComfortHeatmap', card('Comfort heatmap'));
  await capture('ApplianceBreakdown', card('Appliance energy breakdown'));

  await nav('What-If Lab');
  await heading('Baseline').waitFor();
  await page.getByLabel('Strategy to rerun').selectOption('optimizer');
  const edited = pending('/api/whatif');
  await page.getByRole('slider', { name: 'Solar capacity', exact: true }).focus();
  await page.keyboard.press('ArrowRight');
  assert((await edited).ok());
  await page.locator('.previous-result').waitFor({ state: 'hidden' });
  await heading('Optimizer').waitFor();
  await capture('WhatIfLab', null, card('Optimizer'));
  await nav('Resilience Simulator');
  await heading('Outage timeline').waitFor();
  await page.locator('.recharts-surface').last().waitFor();
  await capture('ResilienceSimulator', null, card('Outage timeline'));

  await nav('Investment Advisor');
  await page.getByRole('button', { name: 'Estimate payback' }).click();
  await page.locator('.advisor-metrics').nth(2).waitFor();
  await capture('InvestmentAdvisor', heading('Options ranked by discounted payback').locator('..'));

  await nav('Reports and Scenarios');
  const snapshots = [];
  for (const [name, battery_enabled] of [
    ['Household · solar and battery', true],
    ['Household · solar only', false],
  ]) {
    const saved = await context.request.post(origin + '/api/scenarios', {
      data: {
        name,
        request: {
          preset: {
            id: 'household',
            date: '2026-06-15',
            mode: 'balanced',
            seed: 42,
            battery_enabled,
          },
          offline: true,
        },
      },
    });
    assert(saved.ok(), await saved.text());
    const snapshot = await saved.json();
    snapshots.push(snapshot.id);
  }
  await page.reload();
  await page.getByLabel('First saved scenario').selectOption(snapshots[0]);
  await page.getByLabel('Second saved scenario').selectOption(snapshots[1]);
  await card('Compare saved scenarios')
    .getByRole('heading', { name: 'Household · solar and battery' })
    .waitFor();
  await card('Compare saved scenarios')
    .getByRole('heading', { name: 'Household · solar only' })
    .waitFor();
  await capture('ScenarioComparison', card('Compare saved scenarios'));

  await nav('Welcome and Setup Wizard');
  await page.getByRole('button', { name: /Household.*Karachi/ }).click();
  await capture('SetupSiteType', null, page.locator('.wizard-fieldset'));
  for (let step = 0; step < 3; step++)
    await page.getByRole('button', { name: 'Next', exact: true }).click();
  await capture('SetupTariff', null, page.locator('.wizard-fieldset'));
  for (let step = 0; step < 2; step++)
    await page.getByRole('button', { name: 'Next', exact: true }).click();
  await page.getByLabel('Plan date').fill('2026-06-15');
  await page.getByRole('button', { name: 'Run comparison' }).click();
  await page.getByRole('link', { name: 'Open dashboard' }).waitFor();
  await capture('ResultSummary', page.locator('.result-summary'));
  await page.setViewportSize({ width: 768, height: 900 });
  await nav('Command Center');
  if (await recent.locator('option[value="demo"]').count()) await recent.selectOption('demo');
  await page
    .getByText(/· Offline demo/)
    .first()
    .waitFor();
  await page.getByText('Gross-bill savings', { exact: true }).waitFor();
  await capture('ControlCenterTablet', null, page.locator('.kpi-grid'));
  assert.deepEqual(errors, []);
  await mkdir(output, { recursive: true });
  const python =
    process.env.HELIOMIND_CAPTURE_PYTHON ??
    join(
      root,
      'backend',
      '.venv',
      process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
    );
  const converted = spawnSync(
    python,
    [join(root, 'tools', 'optimize_screenshots.py'), scratch, output],
    { stdio: 'inherit' },
  );
  if (converted.error) throw converted.error;
  assert.equal(converted.status, 0);
} finally {
  await browser.close();
  await rm(scratch, { recursive: true, force: true });
}
