import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import fixture from '../../test/fixtures/m9-contract.json';
import { comparisonSchema, strategyKeys } from '../../lib/planning-api';
import { required } from '../../test/required';
import { AnalysisContext, type AnalysisState } from './analysis-context';
import { applianceEnergy, chartSeries, comfortState, mapComparison } from './plan-data';
import CommandCenter from './CommandCenter';
import TimelineExplorer from './TimelineExplorer';
import { DecisionExplainer } from './DecisionExplainer';

const site = required(fixture.sites.find((item) => item.site_type === 'household'));
const group = required(site.appliances[0]);
const zone = required(site.zones[0]);
const timestamp = (step: number) => new Date(Date.UTC(2026, 5, 15, 0, step * 15)).toISOString();
const intervals = Array.from({ length: 96 }, (_, step) => ({
  starts_at: timestamp(step),
  ends_at: timestamp(step + 1),
  tariff_period: 'Shoulder',
  tariff_kind: 'shoulder',
  price_per_kwh: 40,
  solar_potential_kw: 4,
  solar_to_load_kw: 2,
  solar_to_battery_kw: 1,
  battery_discharge_kw: 0.5,
  battery_soc_percent: 55,
  grid_to_load_kw: 1.5,
  grid_to_battery_kw: 0.25,
  served_load_kw: 4,
  requested_load_kw: 4,
  grid_available: true,
  critical_shortfall_kw: 0,
  action_codes: ['SOLAR_DIRECT'],
  reason_code: 'SOLAR_DIRECT',
  explanation: 'Solar serves the occupied room.',
  zones: [
    {
      zone_id: zone.id,
      occupied: true,
      setpoint_c: 25,
      indoor_temperature_c: step === 1 ? 30 : 25,
    },
  ],
  appliances: [{ group_id: group.id, served_kw: 4 }],
}));
const response = comparisonSchema.parse({
  ...fixture.comparison,
  inputs: {
    scenario: { site, name: 'Household plan' },
    weather: {},
    load_settings: {},
    metrics_settings: {},
    optimizer_settings: {},
  },
  results: Object.fromEntries(
    strategyKeys.map((key) => [
      key,
      {
        ...fixture.comparison.results[key],
        plan: {
          intervals,
          kpis: {
            solar_self_consumption_percent: 75,
            grid_carbon_kg: key === 'baseline' ? 12 : 9,
            served_load_kwh: 96,
          },
        },
      },
    ]),
  ),
});
const model = mapComparison(response);
function state(overrides: Partial<AnalysisState> = {}): AnalysisState {
  return {
    data: model,
    loading: false,
    error: null,
    retry: vi.fn(),
    mode: 'balanced',
    changeMode: vi.fn(),
    strategy: 'optimizer',
    changeStrategy: vi.fn(),
    name: 'Household plan',
    ...overrides,
  };
}
function mount(child: React.ReactNode, value = state()) {
  return render(
    <MemoryRouter>
      <AnalysisContext.Provider value={value}>{child}</AnalysisContext.Provider>
    </MemoryRouter>,
  );
}

describe('simulation data mapping', () => {
  it('maps only solar, storage and grid delivered to load and keeps SOC and tariff aligned', () => {
    const source = required(intervals[31]);
    expect(chartSeries(model.plans.rules)).toHaveLength(96);
    expect(chartSeries(model.plans.rules)[31]).toEqual({
      step: 31,
      solar: source.solar_to_load_kw,
      battery: source.battery_discharge_kw,
      grid: source.grid_to_load_kw,
      soc: source.battery_soc_percent,
      tariff: source.tariff_kind,
    });
  });
  it('integrates actual served group power over quarter-hour intervals and distinguishes comfort occupancy', () => {
    expect(applianceEnergy(model.plans.rules, model.site)?.[0]?.kwh).toBe(96);
    expect(
      comfortState(required(model.plans.rules.intervals[1]), required(model.site.zones[0])),
    ).toBe('Above band');
    expect(
      comfortState(
        { ...required(model.plans.rules.intervals[1]), zones: [] },
        required(model.site.zones[0]),
      ),
    ).toBe('Missing');
  });
  it('rejects misaligned timestamps across strategies', () => {
    const wrong = structuredClone(response);
    wrong.results.rules.plan = {
      intervals: [
        ...intervals.slice(1),
        { ...required(intervals[0]), starts_at: timestamp(96), ends_at: timestamp(97) },
      ],
      kpis: model.plans.rules.kpis,
    };
    expect(() => mapComparison(wrong)).toThrow('aligned');
  });
});
describe('analysis components', () => {
  it('shows all six KPIs, separate bill fields and strategy/mode controls', () => {
    const value = state();
    mount(<CommandCenter />, value);
    expect(screen.getByText('Gross-bill savings')).toBeVisible();
    expect(screen.getByText('405.95')).toBeVisible();
    expect(screen.getByText('Inventory credit')).toBeVisible();
    expect(screen.getByText('Adjusted cost')).toBeVisible();
    expect(screen.getByText('CO₂ avoided')).toBeVisible();
    fireEvent.change(screen.getByLabelText('Strategy'), { target: { value: 'baseline' } });
    fireEvent.change(screen.getByLabelText('Decision mode'), { target: { value: 'eco' } });
    expect(value.changeStrategy).toHaveBeenCalledWith('baseline');
    expect(value.changeMode).toHaveBeenCalledWith('eco');
  });
  it('shows no-run, loading and retry states', () => {
    const a = mount(<CommandCenter />, state({ data: null }));
    expect(screen.getByRole('link', { name: 'Open Setup' })).toHaveAttribute('href', '/setup');
    a.unmount();
    const b = mount(<CommandCenter />, state({ data: null, loading: true }));
    expect(screen.getByText(/Loading simulated comparison/)).toBeVisible();
    b.unmount();
    const value = state({ data: null, error: 'Weather unavailable' });
    mount(<CommandCenter />, value);
    expect(screen.getByRole('alert')).toHaveTextContent('Weather unavailable');
    fireEvent.click(screen.getByRole('button', { name: 'Retry comparison' }));
    expect(value.retry).toHaveBeenCalledOnce();
  });
  it('shows Rules fallback and a clear interval-data gap', () => {
    const data = structuredClone(model);
    data.comparison.results.optimizer.fallback = true;
    const view = mount(<CommandCenter />, state({ data }));
    expect(screen.getByText(/Optimizer used Rules fallback/)).toBeVisible();
    view.unmount();
    mount(<DecisionExplainer row={undefined} label="Optimizer" site={model.site} />);
    expect(screen.getByText(/Interval data is missing/)).toBeVisible();
  });
  it('synchronizes the interval explainer and both strategy views with the scrubber', () => {
    mount(<TimelineExplorer />);
    fireEvent.change(screen.getByRole('slider'), { target: { value: '1' } });
    const panel = screen.getByRole('region', { name: 'Optimizer decision explainer' });
    expect(within(panel).getByText('SOLAR_DIRECT')).toBeVisible();
    expect(within(panel).getByText(/Indoor 30/)).toBeVisible();
    fireEvent.change(screen.getByLabelText('Chart view'), { target: { value: 'side' } });
    expect(
      within(screen.getByRole('region', { name: 'Baseline decision explainer' })).getByText(
        /Indoor 30/,
      ),
    ).toBeVisible();
    expect(screen.getByRole('heading', { name: 'Comfort heatmap' })).toBeVisible();
    expect(screen.getByRole('heading', { name: 'Appliance energy breakdown' })).toBeVisible();
  });
});
