import { useEffect, useState } from 'react';
import { z } from 'zod';
import { requestJSON, strategySummarySchema } from '../../lib/planning-api';
import type { Analysis } from '../analysis/plan-data';

const n = z.number();
const text = z.string();
const meta = z.looseObject({
  simulated: z.literal(true),
  perfect_foresight: z.literal(true),
  date: text,
  seed: n,
  weather_source: text,
  assumptions_version: text,
  fallback: z.boolean(),
});
const common = z.object({ metadata: meta, assumptions: z.array(text) });
const deltaSchema = z.object({
  gross_bill: n,
  inventory_credit: n,
  adjusted_cost: n,
  comfort_percentage: n.nullable(),
  unmet_degree_hours: n,
  peak_hour_grid_kwh: n,
  battery_cycles: n.nullable(),
});
export const whatIfSchema = common.extend({
  original: z.record(text, strategySummarySchema),
  results: z.record(text, strategySummarySchema),
  deltas: z.record(text, deltaSchema),
  cache_hit: z.boolean(),
});
const survival = z.object({
  survival_hours: n,
  capped: z.boolean(),
  failure_at: text.nullable(),
  reason_codes: z.array(text),
  explanation: text,
  timeline: z.array(
    z.object({
      elapsed_hours: n,
      timestamp: text,
      battery_soc_percent: n.nullable(),
      indoor_temperature_c: z.record(text, n),
      solar_kw: n,
      critical_served_kw: n,
      cooling_kw: n,
      reason_codes: z.array(text),
    }),
  ),
});
export const resilienceSchema = common.extend({
  critical_only: survival,
  critical_and_cooling: survival,
  simulated_hours: n,
  requested_hours: n,
});
export const economicsSchema = z.object({
  solar_price_per_kw: n,
  battery_price_per_kwh: n,
  discount_rate: n,
  annual_degradation: n,
  analysis_years: n,
  season_day_weights: z.tuple([n, n, n, n]),
  season_mean_c: z.tuple([n, n, n, n]),
});
const upgrade = z.object({ solar_kw: n, battery_kwh: n });
export const defaultsSchema = z.object({ economics: economicsSchema, options: z.array(upgrade) });
export const advisorSchema = common.extend({
  currency: text,
  economics: economicsSchema,
  elapsed_seconds: n,
  total_options: n,
  cache_hit: z.boolean(),
  options: z.array(
    z.object({
      upgrade,
      investment: n,
      annual_savings: n.nullable(),
      simple_payback_years: n.nullable(),
      discounted_payback_years: n.nullable(),
      payback_status: z.enum([
        'payback',
        'none_negative_savings',
        'none_zero_savings',
        'none_within_horizon',
        'infeasible',
      ]),
      days: z.array(
        z.object({
          metadata: meta,
          represented_days: n,
          mean_temperature_c: n,
          original_gross_bill: n,
          upgraded_gross_bill: n,
          original_comfort_percentage: n.nullable(),
          upgraded_comfort_percentage: n.nullable(),
        }),
      ),
    }),
  ),
});
export type Economics = z.infer<typeof economicsSchema>;
export type Survival = z.infer<typeof survival>;
export type Provenance = z.infer<typeof common>;
export function originalRequest(data: Analysis) {
  const {
    scenario,
    weather,
    load_settings,
    metrics_settings,
    optimizer_settings,
    rule_parameters,
  } = data.inputs;
  return {
    scenario,
    weather,
    load_settings,
    metrics_settings,
    optimizer_settings,
    rule_parameters,
    offline: true,
  };
}

function cancelled(controller: AbortController): boolean {
  return controller.signal.aborted;
}

export function useExploreRequest<T>(
  path: string,
  schema: z.ZodType<T>,
  body: string | null,
  debounce = 0,
) {
  const [result, setResult] = useState<{ key: string; value: T }>();
  const [failed, setFailed] = useState<{ key: string; message: string }>();
  const [attempt, setAttempt] = useState(0);
  const key = path + '|' + String(attempt) + '|' + (body ?? '');
  const error = failed?.key === key ? failed.message : null;
  const ready = result?.key === key;
  const loading = body !== null && !ready && !error;
  useEffect(() => {
    if (body === null) return;
    const controller = new AbortController();
    async function load() {
      if (cancelled(controller)) return;
      try {
        const payload = await requestJSON(
          path,
          { signal: controller.signal, ...(body === 'GET' ? {} : { method: 'POST', body }) },
          120000,
        );
        const parsed = schema.safeParse(payload);
        if (!parsed.success) throw new Error('The API returned incomplete simulation data.');
        if (!cancelled(controller)) setResult({ key, value: parsed.data });
      } catch (reason) {
        if (!cancelled(controller))
          setFailed({
            key,
            message: reason instanceof Error ? reason.message : 'The request failed.',
          });
      }
    }
    const timer = window.setTimeout(() => {
      void load();
    }, debounce);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [body, debounce, key, path, schema]);
  return {
    data: result?.value,
    loading,
    stale: !ready,
    error,
    retry: () => {
      setAttempt((value) => value + 1);
    },
  };
}
