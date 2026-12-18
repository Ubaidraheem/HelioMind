import { beforeEach, describe, expect, it, vi } from 'vitest';
import fixtures from '../test/fixtures/m9-contract.json';
import { siteSchema } from './domain';
import {
  compareSite,
  comparisonRequest,
  grossSavings,
  PlanningError,
  requestJSON,
  saveSite,
  summarySchema,
} from './planning-api';
const site = siteSchema.parse(fixtures.sites[0]);
const run = {
  name: 'Household plan',
  date: '2026-06-15',
  mode: 'balanced' as const,
  seed: 42,
  offline: true,
  grid_outages: [],
};
const comparison = { ...fixtures.comparison, inputs: {} };
beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.reject(new Error('Unmocked HTTP is forbidden.'))),
  );
});
describe('typed planning API', () => {
  it('uses explicit editable scenario inputs and offline weather without changing appliance schedules', () => {
    const payload = comparisonRequest(site, run);
    expect(payload.scenario.site).toEqual(site);
    expect(payload.scenario.id).toBe(site.id);
    expect(payload.scenario.random_seed).toBe(42);
    expect(payload.offline).toBe(true);
  });
  it('rejects incomplete comparison roles and swapped savings bases', async () => {
    const wrong = structuredClone(comparison);
    wrong.results.rules.headline_savings.basis = 'adjusted_cost';
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(Response.json(wrong))),
    );
    await expect(compareSite(site, run, new AbortController().signal)).rejects.toThrow(
      'incomplete comparison',
    );
  });
  it('rejects irreconcilable gross, inventory and adjusted cost fields', async () => {
    const wrong = structuredClone(comparison);
    wrong.results.rules.adjusted_cost += 5;
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.resolve(Response.json(wrong))),
    );
    await expect(compareSite(site, run, new AbortController().signal)).rejects.toThrow(
      'do not reconcile',
    );
  });
  it('reports structured backend validation without losing field messages', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          Response.json(
            {
              error: {
                message: 'Invalid input',
                details: [{ field: 'site.battery.initial_soc_percent', message: 'Out of bounds' }],
              },
            },
            { status: 422 },
          ),
        ),
      ),
    );
    await expect(requestJSON('/api/sites', {})).rejects.toMatchObject({
      status: 422,
      details: [{ field: 'site.battery.initial_soc_percent', message: 'Out of bounds' }],
    });
  });
  it('safely recovers a lost create acknowledgement without overwriting another site', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(
        Response.json({ error: { message: 'Exists', details: [] } }, { status: 409 }),
      )
      .mockResolvedValueOnce(Response.json({ site }));
    vi.stubGlobal('fetch', fetcher);
    expect(await saveSite(site, null, new AbortController().signal)).toEqual(site);
    expect(fetcher.mock.calls.map((call) => (call[1] as RequestInit).method)).toEqual([
      'POST',
      undefined,
    ]);
  });
  it('refuses a conflicting reference belonging to a different site', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValueOnce(Response.json({}, { status: 409 }))
        .mockResolvedValueOnce(Response.json({ site: { ...site, name: 'Other site' } })),
    );
    await expect(saveSite(site, null, new AbortController().signal)).rejects.toMatchObject({
      status: 409,
    });
  });
  it('updates a known saved site instead of POSTing a duplicate', async () => {
    const fetcher = vi.fn<typeof fetch>(() => Promise.resolve(Response.json({ site })));
    vi.stubGlobal('fetch', fetcher);
    await saveSite(site, site.id, new AbortController().signal);
    expect(fetcher.mock.calls[0]?.[0]).toBe('/api/sites/' + site.id);
    expect(fetcher.mock.calls[0]?.[1]?.method).toBe('PUT');
  });
  it('cancels timed-out requests with a retryable draft-safe message', async () => {
    vi.useFakeTimers();
    vi.stubGlobal(
      'fetch',
      vi.fn(
        (_input: RequestInfo | URL, options?: RequestInit) =>
          new Promise((_resolve, reject) => {
            options?.signal?.addEventListener('abort', () => {
              reject(new DOMException('Aborted', 'AbortError'));
            });
          }),
      ),
    );
    const result = requestJSON('/api/compare', {}, 100);
    const rejected = expect(result).rejects.toBeInstanceOf(PlanningError);
    await vi.advanceTimersByTimeAsync(101);
    await rejected;
  });
  it('keeps headline gross savings independent of inventory credit and suppresses infeasible savings', () => {
    const summary = summarySchema.parse(fixtures.comparison);
    const a = {
      ...summary.results.baseline,
      gross_bill: 100,
      adjusted_cost: 5,
      inventory_credit: 95,
    };
    const b = {
      ...summary.results.rules,
      gross_bill: 80,
      adjusted_cost: -20,
      inventory_credit: 100,
    };
    expect(grossSavings(a, b)).toEqual({ amount: 20, percent: 20 });
    expect(grossSavings({ ...a, gross_bill: 0 }, b).percent).toBeNull();
    expect(grossSavings(a, { ...b, valid_for_comparison: false })).toEqual({
      amount: null,
      percent: null,
    });
  });
});
