import { z } from 'zod';
import { catalogSchema, siteSchema, type Site } from './domain';
import { canonicalSite, type RunSettings } from '../features/wizard/validation';

export const strategyKeys = [
  'baseline',
  'comfort_matched_reference',
  'rules',
  'optimizer',
] as const;
export const strategyLabels = {
  baseline: 'Baseline',
  comfort_matched_reference: 'Comfort-matched reference',
  rules: 'Rules',
  optimizer: 'Optimizer',
} as const;
const metadataSchema = z.looseObject({
  simulated: z.literal(true),
  perfect_foresight: z.literal(true),
  assumptions_version: z.string(),
  strategy: z.string(),
  mode: z.string().nullable(),
  date: z.string().nullable(),
  seed: z.number().nullable(),
  weather_source: z.enum(['synthetic', 'Open-Meteo']).nullable(),
  fallback: z.boolean(),
});
const savingsSchema = z.looseObject({
  basis: z.enum(['gross_bill', 'adjusted_cost']),
  amount: z.number().nullable(),
  percent: z.number().nullable(),
  reason: z.string().nullable(),
});
export const strategySummarySchema = z.looseObject({
  gross_bill: z.number(),
  inventory_credit: z.number().nonnegative(),
  adjusted_cost: z.number(),
  currency: z.string(),
  comfort_percentage: z.number().min(0).max(100).nullable(),
  unmet_degree_hours: z.number().nonnegative(),
  peak_hour_grid_kwh: z.number().nonnegative(),
  battery_cycles: z.number().nonnegative().nullable(),
  metadata: metadataSchema,
  fallback: z.boolean(),
  fallback_reason: z.string().nullable(),
  valid_for_comparison: z.boolean(),
  issues: z.array(z.string()).default([]),
  negative_adjusted_cost_explanation: z.string().nullable(),
  headline_savings: savingsSchema.extend({ basis: z.literal('gross_bill') }),
  comfort_reference_gross_bill_savings: savingsSchema
    .extend({ basis: z.literal('gross_bill') })
    .nullable(),
  adjusted_cost_savings: savingsSchema.extend({ basis: z.literal('adjusted_cost') }),
});
export const summarySchema = z.strictObject({
  metadata: metadataSchema,
  input_hash: z.string(),
  results: z.object({
    baseline: strategySummarySchema,
    comfort_matched_reference: strategySummarySchema,
    rules: strategySummarySchema,
    optimizer: strategySummarySchema,
  }),
});
export const comparisonSchema = z.looseObject({
  metadata: metadataSchema,
  input_hash: z.string(),
  inputs: z.record(z.string(), z.unknown()),
  results: z.object({
    baseline: strategySummarySchema,
    comfort_matched_reference: strategySummarySchema,
    rules: strategySummarySchema,
    optimizer: strategySummarySchema,
  }),
});
export type Comparison = z.infer<typeof comparisonSchema>;
export type ComparisonSummary = z.infer<typeof summarySchema>;
export type StrategySummary = z.infer<typeof strategySummarySchema>;
export interface APIDetail {
  field: string;
  message: string;
}
export class PlanningError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly details: APIDetail[] = [],
  ) {
    super(message);
    this.name = 'PlanningError';
  }
}
export async function requestJSON(
  path: string,
  options: RequestInit,
  timeout = 15000,
): Promise<unknown> {
  const controller = new AbortController();
  const abort = () => {
    controller.abort();
  };
  options.signal?.addEventListener('abort', abort, { once: true });
  if (options.signal?.aborted) controller.abort();
  const timer = window.setTimeout(abort, timeout);
  try {
    const response = await fetch(path, {
      ...options,
      signal: controller.signal,
      cache: 'no-store',
      headers: new Headers({
        'Content-Type': 'application/json',
        ...Object.fromEntries(new Headers(options.headers)),
      }),
    });
    const body: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      const parsed = z
        .looseObject({
          error: z.looseObject({
            message: z.string(),
            details: z.array(z.looseObject({ field: z.string(), message: z.string() })),
          }),
        })
        .safeParse(body);
      throw new PlanningError(
        parsed.success
          ? parsed.data.error.message
          : `The API returned HTTP ${String(response.status)}.`,
        response.status,
        parsed.success ? parsed.data.error.details : [],
      );
    }
    return body;
  } catch (error) {
    if (controller.signal.aborted)
      throw new PlanningError(
        'The request was interrupted or timed out. Your draft is safe; retry when ready.',
        408,
      );
    throw error;
  } finally {
    window.clearTimeout(timer);
    options.signal?.removeEventListener('abort', abort);
  }
}
export async function getPresets(signal: AbortSignal): Promise<Site[]> {
  const parsed = z
    .looseObject({ sites: z.array(siteSchema) })
    .safeParse(await requestJSON('/api/presets', { signal }));
  if (!parsed.success) throw new PlanningError('The API returned an invalid preset catalog.', 502);
  return parsed.data.sites;
}
export async function getApplianceCatalog(signal: AbortSignal) {
  const parsed = z
    .looseObject({ appliances: z.array(catalogSchema) })
    .safeParse(await requestJSON('/api/catalog/appliances', { signal }));
  if (!parsed.success)
    throw new PlanningError('The API returned an invalid appliance catalog.', 502);
  return parsed.data.appliances;
}
export function comparisonRequest(site: Site, run: RunSettings) {
  return {
    scenario: {
      id: site.id,
      name: run.name.trim(),
      site: canonicalSite(site),
      start_date: run.date,
      mode: run.mode,
      random_seed: run.seed,
      grid_outages: run.grid_outages,
    },
    offline: run.offline,
  };
}
function canonical(value: unknown): string {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (value !== null && typeof value === 'object')
    return (
      '{' +
      Object.entries(value)
        .sort(([a], [b]) => a.localeCompare(b))
        .map(([k, v]) => JSON.stringify(k) + ':' + canonical(v))
        .join(',') +
      '}'
    );
  return JSON.stringify(value);
}
export async function saveSite(
  site: Site,
  knownSavedId: string | null,
  signal: AbortSignal,
): Promise<Site> {
  const normalized = canonicalSite(site);
  let body: unknown;
  try {
    body = await requestJSON(
      knownSavedId === site.id ? `/api/sites/${encodeURIComponent(site.id)}` : '/api/sites',
      {
        method: knownSavedId === site.id ? 'PUT' : 'POST',
        body: JSON.stringify(normalized),
        signal,
      },
    );
  } catch (error) {
    if (!(error instanceof PlanningError) || error.status !== 409) throw error;
    // A lost acknowledgement can be retried safely; never overwrite a different existing site.
    const existing = z
      .looseObject({ site: siteSchema })
      .parse(await requestJSON(`/api/sites/${encodeURIComponent(site.id)}`, { signal }));
    if (canonical(existing.site) !== canonical(normalized))
      throw new PlanningError(
        'A different site already uses this reference. Change the site reference before running.',
        409,
        [{ field: 'id', message: 'This reference belongs to a different saved site.' }],
      );
    return existing.site;
  }
  const parsed = z.looseObject({ site: siteSchema }).safeParse(body);
  if (!parsed.success) throw new PlanningError('The API returned an invalid saved site.', 502);
  return parsed.data.site;
}
export async function compareSite(
  site: Site,
  run: RunSettings,
  signal: AbortSignal,
): Promise<Comparison> {
  const parsed = comparisonSchema.safeParse(
    await requestJSON(
      '/api/compare',
      { method: 'POST', body: JSON.stringify(comparisonRequest(site, run)), signal },
      120000,
    ),
  );
  if (!parsed.success)
    throw new PlanningError(
      'The API returned an incomplete comparison. No result was accepted.',
      502,
    );
  for (const key of strategyKeys) {
    const item = parsed.data.results[key];
    if (
      Math.abs(item.adjusted_cost - (item.gross_bill - item.inventory_credit)) >
      1e-6 * Math.max(1, Math.abs(item.gross_bill))
    )
      throw new PlanningError('The comparison cost fields do not reconcile.', 502);
  }
  return parsed.data;
}
export function compactComparison(comparison: Comparison): ComparisonSummary {
  // Strip large plans/predictions from persisted summaries; keep full plans in memory for M10.
  const fields = [
    'gross_bill',
    'inventory_credit',
    'adjusted_cost',
    'currency',
    'comfort_percentage',
    'unmet_degree_hours',
    'peak_hour_grid_kwh',
    'battery_cycles',
    'metadata',
    'fallback',
    'fallback_reason',
    'valid_for_comparison',
    'negative_adjusted_cost_explanation',
    'headline_savings',
    'comfort_reference_gross_bill_savings',
    'adjusted_cost_savings',
  ] as const;
  const results = Object.fromEntries(
    strategyKeys.map((key) => {
      const item = comparison.results[key];
      const plan = z.looseObject({ issues: z.array(z.string()).default([]) }).safeParse(item.plan);
      return [
        key,
        {
          ...Object.fromEntries(fields.map((field) => [field, item[field]])),
          issues: plan.success ? plan.data.issues : item.issues,
        },
      ];
    }),
  );
  return summarySchema.parse({
    metadata: comparison.metadata,
    input_hash: comparison.input_hash,
    results,
  });
}
export function grossSavings(reference: StrategySummary, candidate: StrategySummary) {
  if (!reference.valid_for_comparison || !candidate.valid_for_comparison)
    return { amount: null, percent: null };
  const amount = reference.gross_bill - candidate.gross_bill;
  return {
    amount,
    percent: reference.gross_bill > 0 ? (100 * amount) / reference.gross_bill : null,
  };
}
