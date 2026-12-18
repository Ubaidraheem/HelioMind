import { z } from 'zod';

export const siteTypes = [
  'household',
  'apartment',
  'school',
  'clinic',
  'small_office',
  'community_hall',
] as const;
export const kinds = [
  'ceiling_fan',
  'led_light',
  'inverter_ac',
  'fixed_speed_ac',
  'water_pump',
  'refrigerator',
  'water_heater',
  'washing_machine',
  'computer',
  'ev_charger',
  'server',
  'medical_equipment',
] as const;
export const modes = ['cost_saver', 'balanced', 'comfort_first', 'eco', 'outage_ready'] as const;
export const modeSchema = z.enum(modes);
export const windowStructure = z.strictObject({ start_minute: z.number(), end_minute: z.number() });
export const dutyStructure = z.strictObject({
  weekday: z.array(z.strictObject({ window: windowStructure, fraction: z.number() })),
  weekend: z.array(z.strictObject({ window: windowStructure, fraction: z.number() })),
  idle_fraction: z.number(),
});
export const runStructure = z.strictObject({
  id: z.string(),
  energy_per_run_kwh: z.number(),
  duration_minutes: z.number(),
  earliest_start_minute: z.number(),
  deadline_minute: z.number(),
  power_profile_kw: z.array(z.number()).nullable(),
});
export const configurationStructure = z.strictObject({
  name: z.string(),
  kind: z.enum(kinds),
  rated_watts: z.number(),
  flexibility: z.enum(['critical', 'shiftable', 'thermal', 'normal']),
  critical: z.boolean(),
  follows_occupancy: z.boolean(),
  duty_profile: dutyStructure,
  ac: z
    .strictObject({
      cooling_capacity_kw: z.number(),
      cop: z.number(),
      inverter: z.boolean(),
      minimum_modulation_fraction: z.number(),
    })
    .nullable(),
  runs: z.array(runStructure),
});
export const groupStructure = configurationStructure.extend({
  id: z.string(),
  zone_id: z.string().nullable(),
  count: z.number(),
});
export const zoneStructure = z.strictObject({
  id: z.string(),
  name: z.string(),
  comfort: z.strictObject({
    minimum_c: z.number(),
    preferred_c: z.number(),
    maximum_c: z.number(),
  }),
  thermal: z.strictObject({
    resistance_c_per_kw: z.number(),
    capacitance_kwh_per_c: z.number(),
    background_gain_kw: z.number(),
    occupied_gain_kw: z.number(),
    effective_solar_area_m2: z.number(),
  }),
  occupancy: z.strictObject({
    weekday: z.array(windowStructure),
    weekend: z.array(windowStructure),
  }),
});
export const periodStructure = z.strictObject({
  name: z.string(),
  kind: z.enum(['off_peak', 'shoulder', 'peak']),
  window: windowStructure,
  price_per_kwh: z.number(),
});
export const siteStructure = z.strictObject({
  id: z.string(),
  name: z.string(),
  site_type: z.enum(siteTypes),
  location: z.strictObject({
    city: z.string(),
    latitude: z.number(),
    longitude: z.number(),
    timezone: z.string(),
  }),
  zones: z.array(zoneStructure),
  appliances: z.array(groupStructure),
  solar: z.strictObject({
    capacity_kw: z.number(),
    derate_fraction: z.number(),
    net_metering_enabled: z.boolean(),
  }),
  battery: z.strictObject({
    capacity_kwh: z.number(),
    max_charge_kw: z.number(),
    max_discharge_kw: z.number(),
    initial_soc_percent: z.number(),
    reserve_soc_percent: z.number(),
    minimum_soc_percent: z.number(),
    maximum_soc_percent: z.number(),
    round_trip_efficiency: z.number(),
    wear_cost_per_kwh: z.number(),
  }),
  inverter_ac_limit_kw: z.number(),
  tariff: z.strictObject({
    name: z.string(),
    currency: z.string(),
    weekday: z.array(periodStructure),
    weekend: z.array(periodStructure),
    export_price_per_kwh: z.number(),
    monthly_demand_charge_per_kw: z.number(),
    prior_month_to_date_peak_kw: z.number(),
  }),
});
export type Site = z.infer<typeof siteStructure>;
export type Zone = Site['zones'][number];
export type Group = Site['appliances'][number];
export type TimeWindow = z.infer<typeof windowStructure>;
export type Period = z.infer<typeof periodStructure>;
export type Run = z.infer<typeof runStructure>;
export type Kind = Group['kind'];
export type Mode = z.infer<typeof modeSchema>;
export const acKinds: readonly Kind[] = ['inverter_ac', 'fixed_speed_ac'];
export const essentialKinds: readonly Kind[] = ['refrigerator', 'led_light', 'water_pump'];

type Path = (string | number)[];
export const siteSchema = siteStructure.superRefine((site, ctx) => {
  const issue = (path: Path, message: string) => {
    ctx.addIssue({ code: 'custom', path, message });
  };
  const positive = (value: number, path: Path) => {
    if (!(value > 0)) issue(path, 'Must be greater than zero.');
  };
  const nonnegative = (value: number, path: Path) => {
    if (value < 0) issue(path, 'Must be zero or greater.');
  };
  const range = (value: number, min: number, max: number, path: Path) => {
    if (value < min || value > max)
      issue(path, `Must be between ${String(min)} and ${String(max)}.`);
  };
  const label = (value: string, path: Path) => {
    if (!value.trim() || value.trim().length > 120) issue(path, 'Use 1–120 non-blank characters.');
  };
  const id = (value: string, path: Path) => {
    if (!/^[a-z][a-z0-9_-]{0,79}$/.test(value))
      issue(
        path,
        'Use a lowercase letter first, then letters, digits, underscores or hyphens (up to 80 characters).',
      );
  };
  const minute = (value: number, path: Path) => {
    if (!Number.isInteger(value) || value < 0 || value > 1440 || value % 15)
      issue(path, 'Use a 15-minute boundary between 00:00 and 24:00.');
  };
  const windows = (values: TimeWindow[], path: Path, cover = false, nested = false) => {
    const segments: { start: number; end: number; index: number }[] = [];
    values.forEach((w, index) => {
      const prefix: Path = [...path, index, ...(nested ? ['window'] : [])];
      minute(w.start_minute, [...prefix, 'start_minute']);
      minute(w.end_minute, [...prefix, 'end_minute']);
      if (w.start_minute === 1440 || w.start_minute === w.end_minute)
        issue(
          [...prefix, 'end_minute'],
          'Window must have positive duration; start must be before 24:00.',
        );
      if (w.end_minute > w.start_minute)
        segments.push({ start: w.start_minute, end: w.end_minute, index });
      else {
        segments.push({ start: w.start_minute, end: 1440, index });
        if (w.end_minute) segments.push({ start: 0, end: w.end_minute, index });
      }
    });
    segments.sort((a, b) => a.start - b.start || a.end - b.end);
    let end = 0;
    segments.forEach((segment, i) => {
      if (i > 0 && segment.start < end)
        issue([...path, segment.index], 'Schedule windows overlap, including across midnight.');
      if (cover && segment.start !== end)
        issue(path, 'Tariff must cover every minute without gaps or overlaps.');
      end = segment.end;
    });
    if (cover && (!segments.length || end !== 1440))
      issue(path, 'Tariff must cover every minute without gaps.');
  };
  const unique = (values: string[], path: Path, field: string) => {
    values.forEach((value, index) => {
      if (values.indexOf(value) !== index)
        issue(
          [...path, index, field],
          `${field === 'name' ? 'Names' : 'Reference IDs'} must be unique here.`,
        );
    });
  };
  id(site.id, ['id']);
  label(site.name, ['name']);
  label(site.location.city, ['location', 'city']);
  label(site.location.timezone, ['location', 'timezone']);
  range(site.location.latitude, -90, 90, ['location', 'latitude']);
  range(site.location.longitude, -180, 180, ['location', 'longitude']);
  try {
    new Intl.DateTimeFormat('en', { timeZone: site.location.timezone.trim() });
  } catch {
    issue(['location', 'timezone'], 'Use a known IANA timezone.');
  }
  if (!site.zones.length) issue(['zones'], 'Add at least one zone.');
  unique(
    site.zones.map((zone) => zone.id),
    ['zones'],
    'id',
  );
  unique(
    site.appliances.map((group) => group.id),
    ['appliances'],
    'id',
  );
  site.zones.forEach((zone, index) => {
    const p: Path = ['zones', index];
    id(zone.id, [...p, 'id']);
    label(zone.name, [...p, 'name']);
    for (const [key, value] of Object.entries(zone.comfort))
      if (value <= -273.15)
        issue([...p, 'comfort', key], 'Temperature must be above absolute zero.');
    const c = zone.comfort;
    if (!(c.minimum_c <= c.preferred_c && c.preferred_c <= c.maximum_c))
      issue(
        [...p, 'comfort', 'preferred_c'],
        'Comfort temperatures must satisfy minimum ≤ preferred ≤ maximum.',
      );
    positive(zone.thermal.resistance_c_per_kw, [...p, 'thermal', 'resistance_c_per_kw']);
    positive(zone.thermal.capacitance_kwh_per_c, [...p, 'thermal', 'capacitance_kwh_per_c']);
    for (const key of [
      'background_gain_kw',
      'occupied_gain_kw',
      'effective_solar_area_m2',
    ] as const)
      nonnegative(zone.thermal[key], [...p, 'thermal', key]);
    windows(zone.occupancy.weekday, [...p, 'occupancy', 'weekday']);
    windows(zone.occupancy.weekend, [...p, 'occupancy', 'weekend']);
  });
  site.appliances.forEach((group, index) => {
    const p: Path = ['appliances', index];
    id(group.id, [...p, 'id']);
    label(group.name, [...p, 'name']);
    positive(group.rated_watts, [...p, 'rated_watts']);
    if (!Number.isInteger(group.count) || group.count < 0)
      issue([...p, 'count'], 'Count must be a non-negative whole number.');
    if (!Number.isFinite((group.count * group.rated_watts) / 1000))
      issue([...p, 'count'], 'Installed group power must be finite.');
    if (group.zone_id !== null && !site.zones.some((zone) => zone.id === group.zone_id))
      issue([...p, 'zone_id'], 'Select an existing zone.');
    if ((group.follows_occupancy || acKinds.includes(group.kind)) && !group.zone_id)
      issue([...p, 'zone_id'], 'This appliance requires a zone.');
    if (essentialKinds.includes(group.kind) && !group.critical)
      issue([...p, 'critical'], 'Refrigerators, lights and pumps must remain critical.');
    if (group.critical !== (group.flexibility === 'critical'))
      issue([...p, 'flexibility'], 'Criticality and critical flexibility must agree.');
    range(group.duty_profile.idle_fraction, 0, 1, [...p, 'duty_profile', 'idle_fraction']);
    for (const day of ['weekday', 'weekend'] as const) {
      const periods = group.duty_profile[day];
      windows(
        periods.map((x) => x.window),
        [...p, 'duty_profile', day],
        false,
        true,
      );
      periods.forEach((entry, j) => {
        range(entry.fraction, 0, 1, [...p, 'duty_profile', day, j, 'fraction']);
      });
    }
    if (group.flexibility !== 'shiftable' && group.runs.length)
      issue([...p, 'runs'], 'Only shiftable appliances can have schedulable runs.');
    if (group.flexibility === 'shiftable') {
      if (group.follows_occupancy)
        issue(
          [...p, 'follows_occupancy'],
          'Uninterrupted shiftable runs cannot be gated by occupancy.',
        );
      if (
        group.duty_profile.idle_fraction ||
        group.duty_profile.weekday.length ||
        group.duty_profile.weekend.length
      )
        issue(
          [...p, 'duty_profile'],
          'Shiftable demand must come from runs, not an additional duty profile.',
        );
      if (group.count > 0 && !group.runs.length)
        issue([...p, 'runs'], 'A shiftable group must specify its requested runs.');
    }
    if (!group.count && group.runs.length)
      issue([...p, 'runs'], 'A zero-count group cannot request runs.');
    if (acKinds.includes(group.kind)) {
      if (!group.ac) issue([...p, 'ac'], 'AC appliances require cooling parameters.');
      if (group.flexibility !== 'thermal')
        issue([...p, 'flexibility'], 'AC appliances use thermal flexibility.');
      if (group.ac && group.ac.inverter !== (group.kind === 'inverter_ac'))
        issue([...p, 'ac', 'inverter'], 'AC kind and inverter setting must agree.');
    } else if (group.ac) issue([...p, 'ac'], 'Non-AC appliances cannot carry cooling parameters.');
    if (group.ac) {
      const a = group.ac;
      positive(a.cooling_capacity_kw, [...p, 'ac', 'cooling_capacity_kw']);
      positive(a.cop, [...p, 'ac', 'cop']);
      range(a.minimum_modulation_fraction, 0, 1, [...p, 'ac', 'minimum_modulation_fraction']);
      if (
        (a.inverter && a.minimum_modulation_fraction === 0) ||
        (!a.inverter && a.minimum_modulation_fraction !== 1)
      )
        issue(
          [...p, 'ac', 'minimum_modulation_fraction'],
          'Inverter minimum modulation must be positive; fixed-speed modulation must equal 1.',
        );
      const watts = (a.cooling_capacity_kw / a.cop) * 1000;
      if (
        !Number.isFinite(watts) ||
        Math.abs(watts - group.rated_watts) >
          1e-9 * Math.max(Math.abs(watts), Math.abs(group.rated_watts))
      )
        issue([...p, 'rated_watts'], 'AC rated watts must equal cooling capacity / COP × 1000.');
    }
    unique(
      group.runs.map((run) => run.id),
      [...p, 'runs'],
      'id',
    );
    group.runs.forEach((run, j) => {
      const r: Path = [...p, 'runs', j];
      id(run.id, [...r, 'id']);
      positive(run.energy_per_run_kwh, [...r, 'energy_per_run_kwh']);
      minute(run.earliest_start_minute, [...r, 'earliest_start_minute']);
      minute(run.deadline_minute, [...r, 'deadline_minute']);
      if (
        !Number.isInteger(run.duration_minutes) ||
        run.duration_minutes <= 0 ||
        run.duration_minutes > 1440 ||
        run.duration_minutes % 15
      )
        issue([...r, 'duration_minutes'], 'Duration must be 15–1440 minutes in 15-minute steps.');
      if (run.duration_minutes > run.deadline_minute - run.earliest_start_minute)
        issue(
          [...r, 'deadline_minute'],
          'Run must fit without interruption inside its same-day window.',
        );
      let maximum = run.energy_per_run_kwh / (run.duration_minutes / 60);
      if (run.power_profile_kw !== null) {
        if (run.power_profile_kw.length !== run.duration_minutes / 15)
          issue([...r, 'power_profile_kw'], 'Power profile needs one value per 15-minute step.');
        run.power_profile_kw.forEach((value, k) => {
          nonnegative(value, [...r, 'power_profile_kw', k]);
        });
        const integrated = run.power_profile_kw.reduce((sum, value) => sum + value, 0) * 0.25;
        if (
          Math.abs(integrated - run.energy_per_run_kwh) >
          1e-9 * Math.max(Math.abs(integrated), Math.abs(run.energy_per_run_kwh))
        )
          issue([...r, 'power_profile_kw'], 'Power profile must integrate to requested energy.');
        maximum = run.power_profile_kw.length ? Math.max(...run.power_profile_kw) : Infinity;
      }
      if (!Number.isFinite(maximum) || maximum > (group.rated_watts / 1000) * group.count + 1e-9)
        issue(
          [...r, 'energy_per_run_kwh'],
          'Run power exceeds installed group capacity or is not finite.',
        );
    });
  });
  nonnegative(site.solar.capacity_kw, ['solar', 'capacity_kw']);
  if (!(site.solar.derate_fraction > 0 && site.solar.derate_fraction <= 1))
    issue(['solar', 'derate_fraction'], 'Derate must be above zero and at most 1.');
  const b = site.battery;
  for (const key of [
    'capacity_kwh',
    'max_charge_kw',
    'max_discharge_kw',
    'wear_cost_per_kwh',
  ] as const)
    nonnegative(b[key], ['battery', key]);
  for (const key of [
    'initial_soc_percent',
    'reserve_soc_percent',
    'minimum_soc_percent',
    'maximum_soc_percent',
  ] as const)
    range(b[key], 0, 100, ['battery', key]);
  if (b.minimum_soc_percent >= b.maximum_soc_percent)
    issue(['battery', 'maximum_soc_percent'], 'Physical SOC minimum must be below maximum.');
  if (
    b.initial_soc_percent < b.minimum_soc_percent ||
    b.initial_soc_percent > b.maximum_soc_percent
  )
    issue(['battery', 'initial_soc_percent'], 'Initial SOC must lie inside physical bounds.');
  if (
    b.reserve_soc_percent < b.minimum_soc_percent ||
    b.reserve_soc_percent > b.maximum_soc_percent
  )
    issue(['battery', 'reserve_soc_percent'], 'Reserve SOC must lie inside physical bounds.');
  if (!b.capacity_kwh && (b.max_charge_kw || b.max_discharge_kw))
    issue(['battery', 'max_charge_kw'], 'An absent battery cannot charge or discharge.');
  if (!(b.round_trip_efficiency > 0 && b.round_trip_efficiency <= 1))
    issue(['battery', 'round_trip_efficiency'], 'Efficiency must be above zero and at most 1.');
  nonnegative(site.inverter_ac_limit_kw, ['inverter_ac_limit_kw']);
  if ((site.solar.capacity_kw > 0 || b.capacity_kwh > 0) && !site.inverter_ac_limit_kw)
    issue(
      ['inverter_ac_limit_kw'],
      'Solar or battery assets require a positive hybrid inverter limit.',
    );
  const t = site.tariff;
  label(t.name, ['tariff', 'name']);
  if (!/^[A-Z]{3}$/.test(t.currency))
    issue(['tariff', 'currency'], 'Use a three-letter uppercase currency code.');
  for (const key of [
    'export_price_per_kwh',
    'monthly_demand_charge_per_kw',
    'prior_month_to_date_peak_kw',
  ] as const)
    nonnegative(t[key], ['tariff', key]);
  for (const day of ['weekday', 'weekend'] as const) {
    const ps = t[day];
    windows(
      ps.map((x) => x.window),
      ['tariff', day],
      true,
      true,
    );
    unique(
      ps.map((x) => x.name.trim()),
      ['tariff', day],
      'name',
    );
    ps.forEach((period, index) => {
      label(period.name, ['tariff', day, index, 'name']);
      nonnegative(period.price_per_kwh, ['tariff', day, index, 'price_per_kwh']);
    });
  }
});
export const catalogSchema = configurationStructure.extend({ justification: z.string() });
export type CatalogEntry = z.infer<typeof catalogSchema>;
