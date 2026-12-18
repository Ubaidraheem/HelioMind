import { z } from 'zod';
import { siteStructure } from '../../lib/domain';
import { strategyKeys, type Comparison } from '../../lib/planning-api';

export type Strategy = (typeof strategyKeys)[number];
const n = z.number();
const label = z.string();
const zone = z.object({
  zone_id: label,
  occupied: z.boolean(),
  setpoint_c: n.nullable(),
  indoor_temperature_c: n,
  reason_code: label.optional(),
  explanation: label.optional(),
});
const intervalSchema = z.object({
  starts_at: label,
  ends_at: label,
  tariff_period: label,
  tariff_kind: z.enum(['off_peak', 'shoulder', 'peak']),
  price_per_kwh: n,
  solar_potential_kw: n,
  solar_to_load_kw: n,
  solar_to_battery_kw: n,
  battery_discharge_kw: n,
  battery_soc_percent: n.nullable(),
  grid_to_load_kw: n,
  grid_to_battery_kw: n,
  served_load_kw: n,
  requested_load_kw: n,
  grid_available: z.boolean(),
  critical_shortfall_kw: n,
  action_codes: z.array(label).optional(),
  reason_code: label.optional(),
  explanation: label.optional(),
  zones: z.array(zone),
  appliances: z.array(z.object({ group_id: label, served_kw: n })).optional(),
});
const planSchema = z.object({
  intervals: z.array(intervalSchema).length(96),
  kpis: z.object({
    solar_self_consumption_percent: n.nullable(),
    grid_carbon_kg: n,
    served_load_kwh: n,
  }),
});
export const resolvedSchema = z.looseObject({
  scenario: z.looseObject({ name: label, site: siteStructure }),
  weather: z.unknown(),
  load_settings: z.unknown(),
  metrics_settings: z.unknown(),
  optimizer_settings: z.unknown(),
});
export type Interval = z.infer<typeof intervalSchema>;
export type Plan = z.infer<typeof planSchema>;
export type Site = z.infer<typeof siteStructure>;

export function mapComparison(comparison: Comparison) {
  const inputs = resolvedSchema.parse(comparison.inputs);
  const plans = Object.fromEntries(
    strategyKeys.map((key) => [key, planSchema.parse(comparison.results[key].plan)]),
  ) as Record<Strategy, Plan>;
  const times = plans.baseline.intervals;
  for (const plan of Object.values(plans)) {
    if (
      plan.intervals.some(
        (row, index) =>
          row.starts_at !== times[index]?.starts_at ||
          row.ends_at !== times[index].ends_at ||
          Date.parse(row.ends_at) - Date.parse(row.starts_at) !== 900000 ||
          (index > 0 && row.starts_at !== plan.intervals.at(index - 1)?.ends_at),
      )
    ) {
      throw new Error('The strategies do not share an aligned 96-interval day.');
    }
  }
  return { comparison, inputs, plans, site: inputs.scenario.site };
}
export type Analysis = ReturnType<typeof mapComparison>;

export function chartSeries(plan: Plan) {
  return plan.intervals.map((row, step) => ({
    step,
    solar: row.solar_to_load_kw,
    battery: row.battery_discharge_kw,
    grid: row.grid_to_load_kw,
    soc: row.battery_soc_percent,
    tariff: row.tariff_kind,
  }));
}
export function comfortState(row: Interval, zone: Site['zones'][number]) {
  const reading = row.zones.find((item) => item.zone_id === zone.id);
  if (!reading) return 'Missing';
  if (!reading.occupied) return 'Unoccupied';
  if (reading.indoor_temperature_c < zone.comfort.minimum_c) return 'Below band';
  if (reading.indoor_temperature_c > zone.comfort.maximum_c) return 'Above band';
  return 'Within band';
}
export function applianceEnergy(plan: Plan, site: Site) {
  if (plan.intervals.some((row) => !row.appliances)) return null;
  const totals = new Map<string, number>();
  for (const row of plan.intervals)
    for (const group of row.appliances ?? []) {
      totals.set(group.group_id, (totals.get(group.group_id) ?? 0) + group.served_kw * 0.25);
    }
  return [...totals]
    .map(([id, kwh]) => ({
      id,
      kwh,
      name: site.appliances.find((group) => group.id === id)?.name ?? id,
      zone:
        site.zones.find(
          (zone) => zone.id === site.appliances.find((group) => group.id === id)?.zone_id,
        )?.name ?? 'Shared',
    }))
    .sort((a, b) => b.kwh - a.kwh);
}
export function timeLabel(value: string, timezone: string) {
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: timezone,
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value));
}
export const number = new Intl.NumberFormat('en', { maximumFractionDigits: 2 });
