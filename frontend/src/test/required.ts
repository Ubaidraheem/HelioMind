export function required<T>(value: T | null | undefined): T {
  if (value === null || value === undefined)
    throw new Error('Expected test fixture value to exist.');
  return value;
}
