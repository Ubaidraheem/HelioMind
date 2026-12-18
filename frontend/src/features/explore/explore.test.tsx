import {
  act,
  cleanup,
  fireEvent,
  render,
  renderHook,
  screen,
  waitFor,
} from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { z } from 'zod';
import fixture from '../../test/fixtures/m9-contract.json';
import { required } from '../../test/required';
import { siteStructure } from '../../lib/domain';
import { comparisonSchema } from '../../lib/planning-api';
import { AnalysisContext, type AnalysisState } from '../analysis/analysis-context';
import type { Analysis, Plan } from '../analysis/plan-data';
import { useExploreRequest } from './explore-api';
import { WhatIf } from './WhatIf';
import { Resilience } from './Resilience';
import { Advisor } from './Advisor';

const site = siteStructure.parse(
  required(fixture.sites.find((item) => item.site_type === 'household')),
);
const comparison = comparisonSchema.parse({ ...fixture.comparison, inputs: {} });
const emptyPlan: Plan = {
  intervals: [],
  kpis: { solar_self_consumption_percent: null, grid_carbon_kg: 0, served_load_kwh: 0 },
};
const data: Analysis = {
  site,
  comparison,
  inputs: {
    scenario: { site, name: 'Household' },
    weather: {},
    load_settings: {},
    metrics_settings: {},
    optimizer_settings: {},
  },
  plans: {
    baseline: emptyPlan,
    comfort_matched_reference: emptyPlan,
    rules: emptyPlan,
    optimizer: emptyPlan,
  },
};
const metadata = { ...comparison.metadata, assumptions_version: 'M11-v1' };
function mount(child: React.ReactNode) {
  const value: AnalysisState = {
    data,
    loading: false,
    error: null,
    retry: vi.fn(),
    mode: 'balanced',
    changeMode: vi.fn(),
    strategy: 'rules',
    changeStrategy: vi.fn(),
    name: 'Household',
  };
  render(
    <MemoryRouter>
      <AnalysisContext.Provider value={value}>{child}</AnalysisContext.Provider>
    </MemoryRouter>,
  );
}
describe('live simulation requests', () => {
  it('debounces, aborts a stale request and retains the last result until replacement', async () => {
    const schema = z.object({ value: z.number() });
    const responses = new Map<string, (value: Response) => void>();
    const signals = new Map<string, AbortSignal | null | undefined>();
    const fetcher = vi.fn<typeof fetch>(
      (_input, options) =>
        new Promise((resolve) => {
          const body = typeof options?.body === 'string' ? options.body : '';
          signals.set(body, options?.signal);
          responses.set(body, resolve);
        }),
    );
    vi.stubGlobal('fetch', fetcher);
    const { result, rerender } = renderHook(
      ({ body }) => useExploreRequest('/api/whatif', schema, body, 15),
      { initialProps: { body: 'first' } },
    );
    await waitFor(() => {
      expect(signals.has('first')).toBe(true);
    });
    await act(async () => {
      required(responses.get('first'))(Response.json({ value: 1 }));
      await Promise.resolve();
    });
    await waitFor(() => {
      expect(result.current.data?.value).toBe(1);
    });
    rerender({ body: 'skipped' });
    rerender({ body: 'second' });
    expect(result.current.stale).toBe(true);
    expect(result.current.data?.value).toBe(1);
    await waitFor(() => {
      expect(signals.has('second')).toBe(true);
    });
    expect(signals.has('skipped')).toBe(false);
    rerender({ body: 'third' });
    expect(signals.get('second')?.aborted).toBe(true);
    await waitFor(() => {
      expect(signals.has('third')).toBe(true);
    });
    await act(async () => {
      required(responses.get('second'))(Response.json({ value: 2 }));
      required(responses.get('third'))(Response.json({ value: 3 }));
      await Promise.resolve();
    });
    await waitFor(() => {
      expect(result.current.data?.value).toBe(3);
    });
  });
  it('shows all seven What-If metrics and sends explicit changes only after editing', async () => {
    const before = comparison.results.rules;
    const change = {
      gross_bill: -10,
      inventory_credit: 0,
      adjusted_cost: -10,
      comfort_percentage: 0,
      unmet_degree_hours: 0,
      peak_hour_grid_kwh: 0,
      battery_cycles: 0,
    };
    const fetcher = vi.fn<typeof fetch>(() =>
      Promise.resolve(
        Response.json({
          metadata,
          assumptions: ['Shared weather'],
          original: { rules: before },
          results: { rules: { ...before, gross_bill: before.gross_bill - 10 } },
          deltas: { rules: change },
          cache_hit: false,
        }),
      ),
    );
    vi.stubGlobal('fetch', fetcher);
    mount(<WhatIf />);
    await screen.findByText('Inventory credit');
    expect(screen.getByText('Battery cycles')).toBeVisible();
    expect(screen.getAllByText('-10 PKR')).toHaveLength(2);
    fireEvent.change(screen.getByRole('slider', { name: 'Solar capacity' }), {
      target: { value: '7' },
    });
    await waitFor(() => {
      expect(fetcher).toHaveBeenCalledTimes(2);
    });
    expect(fetcher.mock.calls[1]?.[1]?.body).toContain('"solar_kw":7');
  });
  it('communicates a finite outage cap and explicitly reports lost comfort', async () => {
    const capped = {
      survival_hours: 2,
      capped: true,
      failure_at: null,
      reason_codes: ['HORIZON_CAP'],
      explanation: 'Service lasted through the horizon.',
      timeline: [],
    };
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          Response.json({
            metadata,
            assumptions: ['Shared reserve'],
            simulated_hours: 2,
            requested_hours: 4,
            critical_only: capped,
            critical_and_cooling: {
              ...capped,
              capped: false,
              survival_hours: 0.5,
              failure_at: '2026-06-15T19:30:00+05:00',
              reason_codes: ['COMFORT_CEILING'],
              explanation: 'The comfort ceiling was exceeded.',
            },
          }),
        ),
      ),
    );
    mount(<Resilience />);
    expect(await screen.findByText('The comfort ceiling was exceeded.')).toBeVisible();
    expect(screen.getByText(/Survived the full simulated horizon/)).toBeVisible();
  });
  it('applies editable prices and communicates negative payback', async () => {
    const economics = {
      solar_price_per_kw: 175000,
      battery_price_per_kwh: 95000,
      discount_rate: 0.08,
      annual_degradation: 0.01,
      analysis_years: 20,
      season_day_weights: [90, 92, 92, 91],
      season_mean_c: [23, 30, 33, 28],
    };
    const upgrade = { solar_kw: 2, battery_kwh: 0 };
    const fetcher = vi.fn<typeof fetch>((_, options) =>
      Promise.resolve(
        options?.method === 'POST'
          ? new Response(
              JSON.stringify({
                metadata,
                economics,
                currency: 'PKR',
                elapsed_seconds: 1,
                total_options: 1,
                cache_hit: false,
                assumptions: ['Gross bill only'],
                options: [
                  {
                    upgrade,
                    investment: 100,
                    annual_savings: -50,
                    simple_payback_years: null,
                    discounted_payback_years: null,
                    payback_status: 'none_negative_savings',
                    days: [],
                  },
                ],
              }) + '\n',
            )
          : Response.json({ economics, options: [upgrade] }),
      ),
    );
    vi.stubGlobal('fetch', fetcher);
    mount(<Advisor />);
    fireEvent.change(await screen.findByLabelText(/Installed solar/), { target: { value: '50' } });
    fireEvent.click(screen.getByRole('button', { name: 'Estimate payback' }));
    expect(await screen.findByText(/annual gross-bill savings are negative/)).toBeVisible();
    expect(fetcher.mock.calls.at(-1)?.[1]?.body).toContain('"solar_price_per_kw":50');
    cleanup();
  });
});
