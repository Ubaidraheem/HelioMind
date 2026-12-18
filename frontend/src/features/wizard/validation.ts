import { z } from 'zod';
import { modeSchema, siteSchema, type Site, type TimeWindow } from '../../lib/domain';

export const stepNames = [
  'Site',
  'Rooms & loads',
  'Energy assets',
  'Tariff',
  'Comfort',
  'Review & run',
] as const;
export const runStructure = z.strictObject({
  name: z.string(),
  date: z.string(),
  mode: modeSchema,
  seed: z.number(),
  offline: z.boolean(),
  grid_outages: z.array(z.strictObject({ start_minute: z.number(), end_minute: z.number() })),
});
export type RunSettings = z.infer<typeof runStructure>;
export interface FieldError {
  path: string;
  message: string;
  step: number;
}
export function stepFor(path: string): number {
  if (path.startsWith('run.')) return 5;
  const relative = path.replace(/^site\./, '');
  if (
    relative.startsWith('appliances') ||
    relative === 'zones' ||
    /^zones\.\d+\.(?:id|name)$/.test(relative)
  )
    return 1;
  if (relative.startsWith('zones')) return 4;
  if (/^(?:solar|battery|inverter_ac_limit_kw)/.test(relative)) return 2;
  if (relative.startsWith('tariff')) return 3;
  return 0;
}
export function errorsFor(
  site: Site | null,
  run: RunSettings,
  raw: Record<string, string> = {},
): FieldError[] {
  const errors: FieldError[] = [];
  if (!site) errors.push({ path: 'site', message: 'Choose a site preset to begin.', step: 0 });
  else {
    const parsed = siteSchema.safeParse(site);
    if (!parsed.success)
      errors.push(
        ...parsed.error.issues.map((issue) => {
          const path = 'site.' + issue.path.map(String).join('.');
          return { path, message: issue.message, step: stepFor(path) };
        }),
      );
  }
  if (!run.name.trim() || run.name.trim().length > 120)
    errors.push({ path: 'run.name', message: 'Use 1–120 non-blank characters.', step: 5 });
  if (!z.iso.date().safeParse(run.date).success)
    errors.push({ path: 'run.date', message: 'Choose a valid calendar date.', step: 5 });
  if (!Number.isInteger(run.seed) || run.seed < 0)
    errors.push({
      path: 'run.seed',
      message: 'Seed must be a non-negative whole number.',
      step: 5,
    });
  const segments: { start: number; end: number; index: number }[] = [];
  run.grid_outages.forEach((w, index) => {
    for (const key of ['start_minute', 'end_minute'] as const)
      if (!Number.isInteger(w[key]) || w[key] < 0 || w[key] > 1440 || w[key] % 15)
        errors.push({
          path: `run.grid_outages.${String(index)}.${key}`,
          message: 'Use a 15-minute boundary between 00:00 and 24:00.',
          step: 5,
        });
    if (w.start_minute === 1440 || w.start_minute === w.end_minute)
      errors.push({
        path: `run.grid_outages.${String(index)}.end_minute`,
        message: 'Outage must have positive duration; start must be before 24:00.',
        step: 5,
      });
    if (w.end_minute > w.start_minute)
      segments.push({ start: w.start_minute, end: w.end_minute, index });
    else {
      segments.push({ start: w.start_minute, end: 1440, index });
      if (w.end_minute) segments.push({ start: 0, end: w.end_minute, index });
    }
  });
  segments.sort((a, b) => a.start - b.start);
  segments.forEach((s, index) => {
    if (index > 0 && s.start < (segments[index - 1]?.end ?? 0))
      errors.push({
        path: `run.grid_outages.${String(s.index)}`,
        message: 'Outage windows must not overlap, including across midnight.',
        step: 5,
      });
  });
  for (const path of Object.keys(raw))
    errors.unshift({ path, message: 'Enter a complete, finite number.', step: stepFor(path) });
  return errors.filter(
    (error, index) => errors.findIndex((other) => other.path === error.path) === index,
  );
}
export function canonicalSite(site: Site): Site {
  return {
    ...site,
    name: site.name.trim(),
    location: {
      ...site.location,
      city: site.location.city.trim(),
      timezone: site.location.timezone.trim(),
    },
    zones: site.zones.map((zone) => ({ ...zone, name: zone.name.trim() })),
    appliances: site.appliances.map((group) => ({ ...group, name: group.name.trim() })),
    tariff: {
      ...site.tariff,
      name: site.tariff.name.trim(),
      weekday: site.tariff.weekday.map((p) => ({ ...p, name: p.name.trim() })),
      weekend: site.tariff.weekend.map((p) => ({ ...p, name: p.name.trim() })),
    },
  };
}
export function minutesLabel(minute: number): string {
  return `${String(Math.floor(minute / 60)).padStart(2, '0')}:${String(minute % 60).padStart(2, '0')}`;
}
export function windowHours(window: TimeWindow): number {
  return ((window.end_minute - window.start_minute + 1440) % 1440 || 1440) / 60;
}
export function installedPower(site: Site): number {
  return site.appliances.reduce(
    (total, group) => total + (group.rated_watts / 1000) * group.count,
    0,
  );
}
