import { required } from '../../test/required';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import fixtures from '../../test/fixtures/m9-contract.json';
import { catalogSchema, siteSchema, type Site } from '../../lib/domain';
import { compactComparison, summarySchema, type Comparison } from '../../lib/planning-api';
import { SetupWizard } from './SetupWizard';
import { createWizardStore, wizardStore } from './store';
import { errorsFor } from './validation';
import { mergePeriod, movePeakWindow, periodSlots, splitPeriod } from './tariff-window';
import { ZonesPage, TariffWeatherPage } from './ConfigurationPages';
import { ResultSummary } from './ResultSummary';
const presets = fixtures.sites.map((site) => siteSchema.parse(site));
const catalog = fixtures.appliances.map((item) => catalogSchema.parse(item));
const household = required(presets.find((site) => site.site_type === 'household'));
const summary = summarySchema.parse(fixtures.comparison);
function memory() {
  const data = new Map<string, string>();
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => {
      data.set(key, value);
    },
    removeItem: (key: string) => {
      data.delete(key);
    },
  };
}
function requestUrl(input: RequestInfo | URL): string {
  return typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
}
function requestBody(options: RequestInit | undefined): string {
  if (typeof options?.body !== 'string') throw new Error('Expected JSON body');
  return options.body;
}
function mockAPI(compare?: () => Promise<Response>) {
  return vi.fn<typeof fetch>(async (input, options) => {
    const url = requestUrl(input);
    if (url === '/api/presets') return Response.json({ sites: presets });
    if (url === '/api/catalog/appliances') return Response.json({ appliances: catalog });
    if (url.startsWith('/api/sites'))
      return Response.json({
        site: JSON.parse(typeof options?.body === 'string' ? options.body : 'null') as unknown,
      });
    if (url === '/api/compare')
      return compare ? compare() : Response.json({ ...summary, inputs: {} });
    throw new Error('Unexpected HTTP: ' + url);
  });
}
function mount(step = 0) {
  if (step) {
    act(() => {
      wizardStore.getState().selectPreset(household);
      wizardStore.getState().goTo(step);
    });
  }
  render(
    <MemoryRouter>
      <SetupWizard />
    </MemoryRouter>,
  );
}
beforeEach(() => {
  wizardStore.getState().setPhase('idle');
  wizardStore.getState().reset();
  localStorage.clear();
  vi.stubGlobal('fetch', mockAPI());
});
afterEach(() => {
  wizardStore.getState().setPhase('idle');
  wizardStore.getState().reset();
});
describe('canonical API validation', () => {
  it('rejects tariff names that become duplicates after backend whitespace trimming', () => {
    const draft = structuredClone(household);
    const first = required(draft.tariff.weekday[0]);
    const second = required(draft.tariff.weekday[1]);
    second.name = first.name + ' ';
    expect(siteSchema.safeParse(draft).success).toBe(false);
  });
  it.each(presets)('accepts every editable preset: $name', (site) => {
    expect(errorsFor(site, wizardStore.getState().run)).toEqual([]);
  });
  it.each(fixtures.validation_cases)('matches backend validation for $path = $value', (test) => {
    const draft: unknown = structuredClone(household);
    let target = draft as Record<string, unknown>;
    const parts = test.path.split('.');
    for (const part of parts.slice(0, -1)) target = target[part] as Record<string, unknown>;
    target[required(parts.at(-1))] = test.value;
    expect(siteSchema.safeParse(draft).success).toBe(test.valid);
  });
  it('validates a tariff crossing midnight and identifies gaps inline', () => {
    const site = structuredClone(household);
    site.tariff.weekday = [
      {
        name: 'Night',
        kind: 'off_peak',
        window: { start_minute: 1200, end_minute: 480 },
        price_per_kwh: 10,
      },
      {
        name: 'Day',
        kind: 'peak',
        window: { start_minute: 480, end_minute: 1200 },
        price_per_kwh: 20,
      },
    ];
    expect(siteSchema.safeParse(site).success).toBe(true);
    required(site.tariff.weekday[1]).window.start_minute = 495;
    expect(siteSchema.safeParse(site).success).toBe(false);
  });
  it('rejects invalid dates, outages and incomplete numeric drafts', () => {
    const run = {
      ...wizardStore.getState().run,
      date: '2026-02-30',
      seed: 1.5,
      grid_outages: [
        { start_minute: 1380, end_minute: 60 },
        { start_minute: 0, end_minute: 30 },
      ],
    };
    const errors = errorsFor(household, run, { 'site.solar.capacity_kw': '' });
    expect(errors.map((e) => e.path)).toEqual(
      expect.arrayContaining([
        'run.date',
        'run.seed',
        'run.grid_outages.1',
        'site.solar.capacity_kw',
      ]),
    );
  });
});
describe('persistent draft store', () => {
  it('recovers shiftable energy correctly after a fractional-count editing error', () => {
    const store = createWizardStore(memory()).store;
    store.getState().selectPreset(household);
    const index = household.appliances.findIndex((group) => group.runs.length);
    const original = required(household.appliances[index]);
    store.getState().resizeGroup(index, 1.5);
    store.getState().resizeGroup(index, original.count * 2);
    const actual = required(store.getState().site?.appliances[index]);
    expect(required(actual.runs[0]).energy_per_run_kwh).toBe(
      required(original.runs[0]).energy_per_run_kwh * 2,
    );
  });
  it('discards input buffers for removed optional profile fields', () => {
    const store = createWizardStore(memory()).store;
    store.getState().selectPreset(household);
    const index = household.appliances.findIndex((group) => group.runs.length);
    store.getState().editSite((d) => {
      const run = d.appliances[index]?.runs[0];
      if (run) run.power_profile_kw = [1];
    });
    store.getState().setNumber(`site.appliances.${String(index)}.runs.0.power_profile_kw.0`, '');
    store.getState().editSite((d) => {
      const run = d.appliances[index]?.runs[0];
      if (run) run.power_profile_kw = null;
    });
    expect(store.getState().rawFields).toEqual({});
  });
  it('restores edits, blank numeric input and active step after refresh', () => {
    const storage = memory();
    const first = createWizardStore(storage).store;
    first.getState().selectPreset(household);
    first.getState().goTo(2);
    first.getState().editSite((d) => {
      d.name = 'My house';
    });
    first.getState().setNumber('site.solar.capacity_kw', '');
    const next = createWizardStore(storage).store.getState();
    expect(next.step).toBe(2);
    expect(next.site?.name).toBe('My house');
    expect(next.rawFields['site.solar.capacity_kw']).toBe('');
    expect(errorsFor(next.site, next.run, next.rawFields).some((e) => e.step === 2)).toBe(true);
    expect(next.phase).toBe('idle');
  });
  it('scales whole-group shiftable runs and restores zero-count requests', () => {
    const store = createWizardStore(memory()).store;
    store.getState().selectPreset(household);
    const i = household.appliances.findIndex((g) => g.runs.length > 0);
    const original = required(household.appliances[i]);
    store.getState().resizeGroup(i, original.count * 2);
    expect(store.getState().site?.appliances[i]?.runs[0]?.energy_per_run_kwh).toBe(
      required(original.runs[0]).energy_per_run_kwh * 2,
    );
    store.getState().resizeGroup(i, 0);
    expect(store.getState().site?.appliances[i]?.runs).toEqual([]);
    store.getState().resizeGroup(i, original.count);
    expect(store.getState().site?.appliances[i]?.runs).toEqual(original.runs);
  });
  it('cannot skip invalid steps and invalidates stale results on editing', () => {
    const store = createWizardStore(memory()).store;
    store.getState().goTo(5);
    expect(store.getState().step).toBe(0);
    store.getState().selectPreset(household);
    store.getState().complete({ ...summary, inputs: {} });
    store.getState().editSite((d) => {
      d.name = 'Edited';
    });
    expect(store.getState().summary).toBeNull();
    expect(store.getState().comparison).toBeNull();
  });
  it('persists only compact summaries while retaining full plans in memory', () => {
    const storage = memory();
    const store = createWizardStore(storage).store;
    store.getState().selectPreset(household);
    const comparison = { ...summary, inputs: { large: 'plan' } } as Comparison;
    store.getState().complete(comparison);
    const next = createWizardStore(storage).store;
    expect(next.getState().summary).toEqual(compactComparison(comparison));
    expect(next.getState().comparison).toBeNull();
    expect(storage.getItem('heliomind-wizard-v1')).not.toContain('large');
  });
  it('handles corrupt storage and quota failures visibly', () => {
    const corrupted = memory();
    corrupted.setItem('heliomind-wizard-v1', 'invalid json');
    const broken = createWizardStore(corrupted);
    expect(broken.store.getState().site).toBeNull();
    expect(broken.getStorageWarning()).toMatch(/could not be read/);
    const denied = createWizardStore({
      ...memory(),
      setItem: () => {
        throw new Error('Quota');
      },
    });
    denied.store.getState().selectPreset(household);
    expect(denied.getStorageWarning()).toMatch(/could not be stored/);
  });
  it('keeps AC electrical watts and cooling capacity consistent', () => {
    const store = createWizardStore(memory()).store;
    store.getState().selectPreset(household);
    const i = household.appliances.findIndex((g) => g.ac);
    store.getState().setNumber(`site.appliances.${String(i)}.ac.cop`, '4');
    const group = required(required(store.getState().site).appliances[i]);
    expect(group.rated_watts).toBe((required(group.ac).cooling_capacity_kw / 4) * 1000);
    expect(siteSchema.safeParse(store.getState().site).success).toBe(true);
  });
  it('remaps invalid input buffers when an earlier array row is removed', () => {
    const store = createWizardStore(memory()).store;
    store.getState().selectPreset(household);
    store.getState().setNumber('site.appliances.1.count', '');
    store.getState().removeItem('site.appliances', 0);
    expect(store.getState().rawFields).toEqual({ 'site.appliances.0.count': '' });
  });
});
describe('tariff boundary operations', () => {
  it('moves peak across midnight without changing prices or leaving gaps', () => {
    const periods = household.tariff.weekday;
    const peak = periods.findIndex((p) => p.kind === 'peak');
    const result = movePeakWindow(periods, peak, 1380, 60);
    const slots = periodSlots(result);
    expect(slots).toHaveLength(96);
    expect(slots.every((i) => i >= 0)).toBe(true);
    expect(required(result[required(slots[0])]).kind).toBe('peak');
    expect(required(result[required(slots[95])]).kind).toBe('peak');
    expect(
      result
        .filter((p) => p.kind === 'peak')
        .every((p) => p.price_per_kwh === required(periods[peak]).price_per_kwh),
    ).toBe(true);
    const site = { ...household, tariff: { ...household.tariff, weekday: result } };
    expect(siteSchema.safeParse(site).success).toBe(true);
  });
  it('splits and merges a tariff without creating a new price default', () => {
    const periods = household.tariff.weekday;
    const split = splitPeriod(periods, 0);
    expect(split.length).toBe(periods.length + 1);
    expect(periodSlots(split).every((i) => i >= 0)).toBe(true);
    const merged = mergePeriod(split, 1);
    expect(periodSlots(merged).map((i) => required(merged[i]).price_per_kwh)).toEqual(
      periodSlots(periods).map((i) => required(periods[i]).price_per_kwh),
    );
  });
});
describe('six editable wizard steps', () => {
  it('does not claim baseline savings against higher comfort service', () => {
    render(
      <MemoryRouter>
        <ResultSummary summary={summary} />
      </MemoryRouter>,
    );
    const baseline = required(document.querySelector<HTMLElement>('[data-strategy="baseline"]'));
    expect(within(baseline).getByText('Unavailable — comfort not matched')).toBeVisible();
  });
  it('maps scenario-name server errors to Plan name, independently of Site name', async () => {
    vi.stubGlobal(
      'fetch',
      mockAPI(() =>
        Promise.resolve(
          Response.json(
            {
              error: {
                message: 'Plan needs a different name',
                details: [{ field: 'scenario.name', message: 'Choose another plan name.' }],
              },
            },
            { status: 422 },
          ),
        ),
      ),
    );
    mount(5);
    fireEvent.click(await screen.findByRole('button', { name: 'Run comparison' }));
    await screen.findByText('Plan needs a different name');
    expect(screen.getByLabelText('Plan name')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByRole('button', { name: 'Run comparison' })).toBeDisabled();
  });
  it('visibly labels online weather fallback instead of showing synthetic provenance alone', () => {
    const result = structuredClone(summary);
    result.metadata.weather_provenance = { fallback_reason: 'transport_error' };
    render(
      <MemoryRouter>
        <ResultSummary summary={result} />
      </MemoryRouter>,
    );
    expect(screen.getByText(/Weather fallback.*could not be reached/)).toBeVisible();
  });
  it('shows negative adjusted cost as credit, while computing headline savings from gross bills', () => {
    const result = structuredClone(summary);
    const rules = result.results.rules;
    rules.inventory_credit = rules.gross_bill + 10;
    rules.adjusted_cost = -10;
    rules.negative_adjusted_cost_explanation = 'Inventory credit, not income.';
    render(
      <MemoryRouter>
        <ResultSummary summary={result} />
      </MemoryRouter>,
    );
    const card = required(document.querySelector<HTMLElement>('[data-strategy="rules"]'));
    expect(within(card).getByText('Inventory credit, not income.')).toBeVisible();
    expect(within(card).getByText(/PKR -10.00/)).toBeVisible();
    const amount = summary.results.baseline.gross_bill - rules.gross_bill;
    expect(within(card).getByText(new RegExp('PKR ' + amount.toFixed(2)))).toBeVisible();
  });
  it('blocks a stale later step when an earlier asset edit becomes invalid', async () => {
    mount(5);
    await screen.findByRole('button', { name: 'Run comparison' });
    act(() => {
      wizardStore.getState().setNumber('site.battery.initial_soc_percent', '101');
    });
    expect(screen.getByRole('button', { name: 'Run comparison' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Review Energy assets' })).toBeVisible();
  });
  it('loads six API presets, prefills details and blocks an invalid site name', async () => {
    mount();
    const user = userEvent.setup();
    await user.click(await screen.findByRole('button', { name: /Household.*Karachi/ }));
    expect(screen.getByLabelText('Site name')).toHaveValue(household.name);
    fireEvent.change(screen.getByLabelText('Site name'), { target: { value: ' ' } });
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    expect(screen.getByLabelText('Site name')).toHaveAttribute('aria-invalid', 'true');
  });
  it('updates counters and computed power, while rejecting fractional counts', async () => {
    mount(1);
    const name = required(household.appliances[0]).name;
    await screen.findAllByRole('button', { name: `Increase ${name}` });
    const before = required(required(wizardStore.getState().site).appliances[0]).count;
    fireEvent.click(required(screen.getAllByRole('button', { name: `Increase ${name}` })[0]));
    expect(required(required(wizardStore.getState().site).appliances[0]).count).toBe(before + 1);
    fireEvent.change(required(screen.getAllByLabelText(`${name} count`)[0]), {
      target: { value: '1.5' },
    });
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    expect(screen.getByText('Installed electrical power estimate')).toBeVisible();
  });
  it('validates asset powers, inverter and SOC bounds inline', async () => {
    mount(2);
    const field = await screen.findByLabelText('Initial state of charge (%)');
    fireEvent.change(field, { target: { value: '101' } });
    expect(field).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    expect(screen.getByText(/connections, not live power dispatch/)).toBeVisible();
  });
  it('moves a peak boundary by keyboard and validates tariff prices', async () => {
    mount(3);
    const handle = required((await screen.findAllByRole('slider'))[0]);
    const value = Number(handle.getAttribute('aria-valuenow'));
    fireEvent.keyDown(handle, { key: 'ArrowLeft' });
    expect(screen.getAllByRole('slider')[0]).toHaveAttribute('aria-valuenow', String(value - 15));
    fireEvent.change(required(screen.getAllByLabelText(/Import price/)[0]), {
      target: { value: '-1' },
    });
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
  });
  it('validates comfort ordering and edits occupancy windows', async () => {
    mount(4);
    const zone = required(household.zones[0]);
    const preferred = await screen.findByLabelText(`${zone.name} preferred (°C)`);
    fireEvent.change(preferred, { target: { value: '90' } });
    expect(preferred).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    expect(screen.getAllByRole('button', { name: 'Add window' }).length).toBe(
      household.zones.length * 2,
    );
  });
  it('reviews and saves the actual site before compare; accepts all four computed summaries', async () => {
    let finish: ((value: Response) => void) | undefined;
    const api = mockAPI(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    vi.stubGlobal('fetch', api);
    mount(5);
    fireEvent.click(await screen.findByRole('button', { name: 'Run comparison' }));
    await screen.findByText('Simulating four strategies…');
    expect(api.mock.calls.filter(([url]) => requestUrl(url).includes('/api/sites'))).toHaveLength(
      1,
    );
    const payload = JSON.parse(
      requestBody(api.mock.calls.find(([url]) => url === '/api/compare')?.[1]),
    ) as {
      scenario: {
        site: Site;
        mode: string;
      };
    };
    expect(payload.scenario.site).toEqual(wizardStore.getState().site);
    expect(payload.scenario.mode).toBe('balanced');
    await act(async () => {
      finish?.(Response.json({ ...summary, inputs: {} }));
      await Promise.resolve();
    });
    expect(
      await screen.findByRole('heading', { name: 'A clearer view of your energy day.' }),
    ).toBeVisible();
    expect(screen.getAllByText('Gross bill')).toHaveLength(4);
    expect(screen.getByRole('link', { name: 'Open dashboard' })).toHaveAttribute('href', '/');
    expect(screen.getAllByText(/Savings vs occupancy-only Baseline/)).toHaveLength(3);
  });
  it('shows server field errors and can retry without creating a second site', async () => {
    let attempts = 0;
    const api = mockAPI(() =>
      Promise.resolve(
        ++attempts === 1
          ? Response.json(
              {
                error: {
                  message: 'Check your seed',
                  details: [{ field: 'scenario.random_seed', message: 'Seed is not accepted.' }],
                },
              },
              { status: 422 },
            )
          : Response.json({ ...summary, inputs: {} }),
      ),
    );
    vi.stubGlobal('fetch', api);
    mount(5);
    fireEvent.click(await screen.findByRole('button', { name: 'Run comparison' }));
    await screen.findByText('Check your seed');
    expect(screen.getByLabelText('Weather seed')).toHaveAttribute('aria-invalid', 'true');
    fireEvent.change(screen.getByLabelText('Weather seed'), { target: { value: '43' } });
    fireEvent.click(screen.getByRole('button', { name: 'Run comparison' }));
    await screen.findByText('A clearer view of your energy day.');
    expect(api.mock.calls.filter(([, options]) => options?.method === 'PUT')).toHaveLength(1);
  });
  it('renders a clearly labelled optimizer Rules fallback', async () => {
    const result = structuredClone(summary);
    result.results.optimizer.fallback = true;
    result.results.optimizer.fallback_reason = 'Forced solver failure';
    vi.stubGlobal(
      'fetch',
      mockAPI(() => Promise.resolve(Response.json({ ...result, inputs: {} }))),
    );
    mount(5);
    fireEvent.click(await screen.findByRole('button', { name: 'Run comparison' }));
    expect(await screen.findByText(/Rules fallback — Forced solver failure/)).toBeVisible();
  });
  it('handles catalog failure and retries', async () => {
    let failed = true;
    const api = mockAPI();
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((...args) =>
        failed ? Promise.reject(new Error('API unavailable')) : api(...args),
      ),
    );
    mount();
    await screen.findByText('API unavailable');
    failed = false;
    fireEvent.click(screen.getByRole('button', { name: 'Retry catalog' }));
    expect(await screen.findByRole('button', { name: /Household.*Karachi/ })).toBeVisible();
  });
  it('preserves the original draft when start-over is declined', async () => {
    mount(2);
    fireEvent.click(await screen.findByRole('button', { name: 'Start over' }));
    fireEvent.click(screen.getByRole('button', { name: 'Keep draft' }));
    expect(wizardStore.getState().site).not.toBeNull();
  });
  it('offers a Setup link on both empty configuration screens', () => {
    const { unmount } = render(
      <MemoryRouter>
        <ZonesPage />
      </MemoryRouter>,
    );
    expect(screen.getByRole('link', { name: 'Open setup wizard' })).toHaveAttribute(
      'href',
      '/setup',
    );
    unmount();
    render(
      <MemoryRouter>
        <TariffWeatherPage />
      </MemoryRouter>,
    );
    expect(screen.getByRole('link', { name: 'Open setup wizard' })).toHaveAttribute(
      'href',
      '/setup',
    );
  });
  it('never hides negative savings or invents comfort for an unoccupied site', async () => {
    const result = structuredClone(summary);
    result.results.rules.gross_bill = summary.results.baseline.gross_bill + 10;
    result.results.rules.adjusted_cost =
      result.results.rules.gross_bill - result.results.rules.inventory_credit;
    result.results.rules.comfort_percentage = null;
    act(() => {
      wizardStore.getState().selectPreset(household);
      wizardStore.getState().goTo(5);
      wizardStore.getState().complete({ ...result, inputs: {} });
    });
    mount();
    const rules = required(document.querySelector('[data-strategy="rules"]'));
    expect(within(rules as HTMLElement).getByText(/PKR -10.00/)).toBeVisible();
    expect(within(rules as HTMLElement).getByText(/N\/A — no occupied/)).toBeVisible();
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Run comparison' })).toBeEnabled();
    });
  });
});
