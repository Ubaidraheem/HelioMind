import type { Strategy } from './plan-data';
export const strategyLabels: Record<Strategy, string> = {
  baseline: 'Baseline',
  comfort_matched_reference: 'Comfort reference',
  rules: 'Rules',
  optimizer: 'Optimizer',
};
export function strategyName(key: Strategy) {
  return strategyLabels[key];
}
