import type { ReactNode } from 'react';
import { Button } from '../../design/primitives/Button';
import { Card } from '../../design/primitives/Card';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { Skeleton } from '../../design/primitives/Skeleton';
import { number } from '../analysis/plan-data';
import type { Provenance } from './explore-api';
import './explore.css';

export function Figure({ value, unit = '' }: { value: number | null; unit?: string }) {
  return (
    <span className="explore-figure">
      {value === null
        ? 'N/A'
        : number.format(Math.abs(value) < 0.005 ? 0 : value) + (unit ? ' ' + unit : '')}{' '}
      <SimulatedBadge />
    </span>
  );
}
export function RequestState({
  loading,
  error,
  retry,
}: {
  loading: boolean;
  error: string | null;
  retry: () => void;
}) {
  return (
    <>
      {loading && (
        <Card className="analysis-card" role="status">
          <p>Calculating simulated results…</p>
          <Skeleton label="Simulation in progress" />
        </Card>
      )}
      {error && (
        <Card className="analysis-card">
          <p role="alert">{error}</p>
          <Button variant="secondary" onClick={retry}>
            Retry
          </Button>
        </Card>
      )}
    </>
  );
}
export function Assumptions({ data, children }: { data: Provenance; children?: ReactNode }) {
  return (
    <Card className="analysis-card">
      <h2>Assumptions</h2>
      {data.metadata.fallback && (
        <p className="analysis-notice" role="status">
          The optimizer used Rules fallback in this comparison.
        </p>
      )}
      <p>
        {data.metadata.weather_source} · {data.metadata.date} · Seed {data.metadata.seed} ·{' '}
        {data.metadata.assumptions_version} <SimulatedBadge />
      </p>
      <ul className="explore-assumptions">
        {data.assumptions.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      {children}
    </Card>
  );
}
