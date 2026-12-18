import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
const origin = process.env.HELIOMIND_UI_URL ?? 'http://127.0.0.1:5173';
const output = fileURLToPath(new URL('../../docs/assets/', import.meta.url));
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const measurements = [];
const problems = [];
const externals = [];
const sites = new Set();
async function settle(page) {
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() =>
    document
      .getAnimations()
      .every(
        (a) =>
          a.effect?.getComputedTiming().iterations === Infinity ||
          a.playState === 'finished' ||
          a.playState === 'idle',
      ),
  );
}
async function capture(page, name) {
  await settle(page);
  // Full-page captures must begin at the top so fixed chrome is not painted mid-document.
  await page.evaluate(() => {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  });
  await page.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
  );
  assert(
    await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    'Horizontal overflow: ' + name,
  );
  if (name.startsWith('m9-result-')) {
    const box = await page.locator('.result-summary').boundingBox();
    assert(box);
    await page.screenshot({ path: output + name + '.png', fullPage: true, clip: box });
  } else await page.screenshot({ path: output + name + '.png', fullPage: true });
  const audit = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
    .analyze();
  assert.deepEqual(
    audit.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      nodes: v.nodes.map((n) => n.target),
    })),
    [],
    name,
  );
}
try {
  for (const [label, viewport] of [
    ['desktop', { width: 1440, height: 1000 }],
    ['tablet', { width: 768, height: 1024 }],
  ]) {
    const context = await browser.newContext({
      viewport,
      reducedMotion: label === 'tablet' ? 'reduce' : 'no-preference',
    });
    const page = await context.newPage();
    page.on('pageerror', (e) => problems.push(e.message));
    page.on('request', (r) => {
      if (!r.url().startsWith(origin) && !r.url().startsWith('data:')) externals.push(r.url());
    });
    const begin = performance.now();
    await page.goto(origin + '/setup');
    await page.getByText('API connected', { exact: true }).waitFor();
    assert(await page.getByRole('button', { name: 'Next', exact: true }).isDisabled());
    await page.getByRole('button', { name: /Household.*Karachi/ }).click();
    await capture(page, `m9-step-1-${label}`);
    await page.getByRole('button', { name: 'Next', exact: true }).click();
    await page.getByRole('heading', { name: 'The loads that make your day.' }).waitFor();
    // Persistence is exercised through UI edits and a real reload, never injected state.
    await page.getByLabel('Room 1 name', { exact: true }).fill('Living room');
    await page.reload();
    await page.getByLabel('Room 1 name', { exact: true }).waitFor();
    assert.equal(await page.getByLabel('Room 1 name', { exact: true }).inputValue(), 'Living room');
    await capture(page, `m9-step-2-${label}`);
    await page.getByRole('button', { name: 'Next', exact: true }).click();
    await page.getByLabel('Solar capacity (kW)').waitFor();
    await capture(page, `m9-step-3-${label}`);
    if (label === 'tablet')
      assert.equal(
        await page.locator('.flow-path').evaluate((el) => el.getAnimations().length),
        0,
        'Reduced-motion flow must not animate',
      );
    await page.getByRole('button', { name: 'Next', exact: true }).click();
    const slider = page.getByRole('slider').first();
    await slider.waitFor();
    const before = Number(await slider.getAttribute('aria-valuenow'));
    await slider.focus();
    await page.keyboard.press('ArrowLeft');
    assert.equal(
      Number(await page.getByRole('slider').first().getAttribute('aria-valuenow')),
      before - 15,
    );
    await page.keyboard.press('ArrowRight');
    assert.equal(
      Number(await page.getByRole('slider').first().getAttribute('aria-valuenow')),
      before,
    );
    // Pointer dragging uses the same accessible 15-minute boundary editor.
    const handle = page.getByRole('slider').first();
    await handle.scrollIntoViewIfNeeded();
    const rect = await handle.boundingBox();
    const bar = await page.locator('.tariff-bar').boundingBox();
    assert(rect && bar);
    await page.mouse.move(rect.x + rect.width / 2, rect.y + rect.height / 2);
    await page.mouse.down();
    await page.mouse.move(rect.x + rect.width / 2 - bar.width / 96, rect.y + rect.height / 2, {
      steps: 3,
    });
    await page.mouse.up();
    assert.equal(
      Number(await page.getByRole('slider').first().getAttribute('aria-valuenow')),
      before - 15,
    );
    await page.getByRole('slider').first().focus();
    await page.keyboard.press('ArrowRight');
    await capture(page, `m9-step-4-${label}`);
    await page.getByRole('button', { name: 'Next', exact: true }).click();
    await page.getByRole('heading', { name: 'Comfort, on your terms.' }).waitFor();
    await capture(page, `m9-step-5-${label}`);
    await page.getByRole('button', { name: 'Next', exact: true }).click();
    await page.getByLabel('Plan date', { exact: true }).fill('2026-06-15');
    await page.getByLabel('Weather seed', { exact: true }).fill('42');
    await capture(page, `m9-step-6-${label}`);
    const save = page.waitForResponse(
      (r) => r.url().endsWith('/api/sites') && r.request().method() === 'POST',
    );
    const compare = page.waitForResponse(
      (r) => r.url().endsWith('/api/compare') && r.request().method() === 'POST',
      { timeout: 120000 },
    );
    const runStart = performance.now();
    await page.getByRole('button', { name: 'Run comparison', exact: true }).click();
    await page.getByText(/Saving your site…|Simulating four strategies…/).waitFor();
    const saved = await save;
    assert.equal(saved.status(), 201);
    const savedBody = await saved.json();
    sites.add(savedBody.site.id);
    const response = await compare;
    assert.equal(response.status(), 200);
    const body = await response.json();
    assert.equal(body.cache.hit, false, 'A fresh site must exercise cold comparison');
    await page.getByRole('heading', { name: 'A clearer view of your energy day.' }).waitFor();
    const elapsed = (performance.now() - begin) / 1000;
    const runSeconds = (performance.now() - runStart) / 1000;
    assert(elapsed < 120, 'Household flow exceeded two minutes');
    assert.equal(await page.locator('.strategy-card').count(), 4);
    for (const [key, result] of Object.entries(body.results)) {
      const card = page.locator(`[data-strategy="${key}"]`);
      assert(
        (await card.innerText()).includes(
          result.gross_bill.toLocaleString('en', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
          }),
        ),
      );
      assert.equal(
        await card
          .getByText('Gross bill', { exact: true })
          .locator('..')
          .getByText('Simulated', { exact: true })
          .count(),
        1,
      );
      assert(result.valid_for_comparison);
    }
    await capture(page, `m9-result-${label}`);
    await page.reload();
    await page.getByRole('heading', { name: 'A clearer view of your energy day.' }).waitFor();
    assert.equal(await page.locator('.strategy-card').count(), 4);
    assert.equal(await page.getByLabel('Plan date', { exact: true }).inputValue(), '2026-06-15');
    // Reusable screens use the same persisted draft and real offline weather provider.
    await page.getByRole('link', { name: 'Zones and Appliances', exact: true }).click();
    await page.getByLabel('Room 1 name', { exact: true }).waitFor();
    assert.equal(await page.getByLabel('Room 1 name', { exact: true }).inputValue(), 'Living room');
    await page.getByRole('link', { name: 'Tariff and Weather', exact: true }).click();
    await page.getByRole('button', { name: 'Load weather preview' }).click();
    await page.getByText(/Source: synthetic/).waitFor();
    assert.equal(await page.locator('.weather-hour').count(), 16);
    measurements.push({
      viewport: label,
      flow_seconds: elapsed,
      run_seconds: runSeconds,
      cache_hit: body.cache.hit,
      summary: Object.fromEntries(
        Object.entries(body.results).map(([k, v]) => [
          k,
          {
            gross_bill: v.gross_bill,
            inventory_credit: v.inventory_credit,
            adjusted_cost: v.adjusted_cost,
            comfort_percentage: v.comfort_percentage,
            unmet_degree_hours: v.unmet_degree_hours,
            fallback: v.fallback,
          },
        ]),
      ),
    });
    await context.close();
    console.log(label + ' passed in ' + elapsed.toFixed(2) + 's');
  }
  assert.deepEqual(problems, []);
  assert.deepEqual(externals, []);
  const report = [
    '# M9 Setup wizard checkpoint',
    '',
    'All figures are **simulated**, using perfect-foresight weather. Real Chrome flows use Household/Balanced/solar+battery, 2026-06-15, seed 42. No browser API mocking or state injection. Each starts with empty browser storage and a new API site; comparisons are cold. The UI renames the first room without changing physics. Tablet respects reduced motion. Timings include UI traversal, reload, step screenshots and accessibility scans (7 per viewport), not a human usability study.',
    '',
    '## Browser flow checks',
    '',
    'Six-step navigation, draft persistence through refresh, keyboard and actual pointer peak-window edits, API create before compare, visible progress, four returned strategies, figures matching API responses, persisted result summary, shared Zones editor, real offline weather preview, no horizontal overflow, and WCAG A/AA scans on every captured state pass. No page errors or external HTTP. Test-created sites are deleted after verification.',
    '',
    '| Viewport | Empty-to-result seconds | Save + compare + render seconds | Compare cache |',
    '| --- | ---: | ---: | --- |',
    ...measurements.map(
      (m) =>
        `| ${m.viewport} | ${m.flow_seconds.toFixed(3)} | ${m.run_seconds.toFixed(3)} | Cold |`,
    ),
    '',
    '## Simulated Household comparison',
    '',
    '| Strategy | Gross bill PKR | Inventory credit PKR | Adjusted cost PKR | Comfort % | Unmet °C·h | Gross savings vs Baseline % |',
    '| --- | ---: | ---: | ---: | ---: | ---: | ---: |',
    ...Object.entries(measurements[0].summary).map(
      ([key, result]) =>
        `| ${key} | ${result.gross_bill.toFixed(2)} | ${result.inventory_credit.toFixed(2)} | ${result.adjusted_cost.toFixed(2)} | ${result.comfort_percentage?.toFixed(2) ?? 'N/A'} | ${result.unmet_degree_hours.toFixed(3)} | ${((100 * (measurements[0].summary.baseline.gross_bill - result.gross_bill)) / measurements[0].summary.baseline.gross_bill).toFixed(2)} |`,
    ),
    '',
    '## Screenshots',
    '',
    '| State | Desktop 1440 × 1000 | Tablet 768 × 1024 |',
    '| --- | --- | --- |',
    ...[
      'Site',
      'Rooms and loads',
      'Solar and storage',
      'Tariff',
      'Comfort and occupancy',
      'Review and Run',
      'Result summary',
    ].map((name, i) => {
      const stem = i === 6 ? 'result' : `step-${i + 1}`;
      return `| ${name} | ![Desktop](assets/m9-${stem}-desktop.png) | ![Tablet](assets/m9-${stem}-tablet.png) |`;
    }),
    '',
    '## Backend changes',
    '',
    'Added only GET `/api/catalog/appliances`, its response schema and API tests. It exposes the existing 12 canonical entries and their editable-estimate justifications. No engine, preset, tariff, solver, economics or numerical-result changes. Fixtures are regenerated with `uv run --locked python -m benchmarks.export_wizard_fixtures` from backend models and a real offline API comparison.',
    '',
    '## Scope and limitations',
    '',
    'The dashboard link points to the existing Command Center route; dashboard and timeline remain M10. Drafts and compact results persist in local browser storage; full plans stay in memory. Run saves the site, not an M12 scenario snapshot. The four-strategy API still computes synchronously and may take longer on other hardware or custom inputs. Automated contrast/accessibility checks do not claim independent accessibility certification.',
    '',
  ];
  await writeFile(
    fileURLToPath(new URL('../../docs/M9_WIZARD_REPORT.md', import.meta.url)),
    report.join('\n'),
  );
  await writeFile(
    output + 'm9-browser-measurements.json',
    JSON.stringify(measurements, null, 2) + '\n',
  );
} finally {
  for (const id of sites) {
    const response = await fetch(origin + '/api/sites/' + encodeURIComponent(id), {
      method: 'DELETE',
    });
    assert.equal(response.status, 200);
  }
  await browser.close();
}
