import type { Period } from '../../lib/domain';

export function periodSlots(periods: readonly Period[]): number[] {
  return Array.from({ length: 96 }, (_, index) => {
    const minute = index * 15;
    return periods.findIndex((period) =>
      period.window.end_minute > period.window.start_minute
        ? minute >= period.window.start_minute && minute < period.window.end_minute
        : minute >= period.window.start_minute || minute < period.window.end_minute,
    );
  });
}
function compress(slots: number[], periods: readonly Period[]): Period[] {
  const chunks: { key: number; start: number; end: number }[] = [];
  slots.forEach((key, index) => {
    const last = chunks.at(-1);
    if (last?.key === key) last.end = (index + 1) * 15;
    else chunks.push({ key, start: index * 15, end: (index + 1) * 15 });
  });
  const first = chunks[0];
  const last = chunks.at(-1);
  if (chunks.length > 1 && first && last && first.key === last.key) {
    last.end = first.end;
    chunks.shift();
  }
  const names = new Set<string>();
  return chunks.map((chunk) => {
    const source = periods[chunk.key];
    if (!source)
      throw new Error('Tariff must cover all 96 intervals before moving its peak window.');
    let name = source.name;
    let part = 2;
    while (names.has(name)) {
      name = `${source.name.slice(0, 105)} (part ${String(part)})`;
      part += 1;
    }
    names.add(name);
    return { ...source, name, window: { start_minute: chunk.start, end_minute: chunk.end } };
  });
}
export function movePeakWindow(
  periods: readonly Period[],
  index: number,
  start: number,
  end: number,
): Period[] {
  if (
    !Number.isInteger(start) ||
    !Number.isInteger(end) ||
    start < 0 ||
    start >= 1440 ||
    end < 0 ||
    end > 1440 ||
    start % 15 ||
    end % 15 ||
    start === end
  )
    return [...periods];
  const target = periods[index];
  if (!target) return [...periods];
  const slots = periodSlots(periods);
  if (slots.some((key) => key < 0)) return [...periods];
  const filled = slots.map((key, t) => {
    if (key !== index) return key;
    for (let distance = 1; distance < 96; distance += 1) {
      const left = slots[(t - distance + 96) % 96];
      if (left !== undefined && left !== index) return left;
      const right = slots[(t + distance) % 96];
      if (right !== undefined && right !== index) return right;
    }
    return index;
  });
  for (let t = 0; t < 96; t += 1) {
    const minute = t * 15;
    const inside = end > start ? minute >= start && minute < end : minute >= start || minute < end;
    if (inside) filled[t] = index;
  }
  return compress(filled, periods);
}
export function splitPeriod(periods: readonly Period[], index: number): Period[] {
  const p = periods[index];
  if (!p) return [...periods];
  const duration = (p.window.end_minute - p.window.start_minute + 1440) % 1440 || 1440;
  if (duration < 30) return [...periods];
  const split = (p.window.start_minute + Math.floor(duration / 30) * 15) % 1440;
  let name = `${p.name.slice(0, 105)} (split)`;
  let suffix = 2;
  while (periods.some((item) => item.name === name)) {
    name = `${p.name.slice(0, 100)} (split ${String(suffix)})`;
    suffix += 1;
  }
  return periods.flatMap((period, i) =>
    i === index
      ? [
          { ...p, window: { start_minute: p.window.start_minute, end_minute: split } },
          { ...p, name, window: { start_minute: split, end_minute: p.window.end_minute } },
        ]
      : [{ ...period, window: { ...period.window } }],
  );
}
export function mergePeriod(periods: readonly Period[], index: number): Period[] {
  if (periods.length < 2) return [...periods];
  const target = periods[index];
  if (!target) return [...periods];
  const slots = periodSlots(periods);
  const start = target.window.start_minute / 15;
  const previous = slots[(start - 1 + 96) % 96];
  if (previous === undefined || previous < 0) return [...periods];
  return compress(
    slots.map((key) => (key === index ? previous : key)),
    periods,
  );
}
