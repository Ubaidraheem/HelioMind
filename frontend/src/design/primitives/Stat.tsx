import type { ReactNode } from 'react';
import { Card } from './Card';
import { SimulatedBadge } from './SimulatedBadge';

export function Stat({
  label,
  value,
  unit,
  description,
  emphasis = false,
}: {
  label: string;
  value: ReactNode;
  unit?: string;
  description?: string;
  emphasis?: boolean;
}) {
  return (
    <Card className={`stat${emphasis ? ' stat-emphasis' : ''}`}>
      <div className="stat-top">
        <span>{label}</span>
        <SimulatedBadge />
      </div>
      <div className="stat-value">
        {value}
        {unit && <span className="stat-unit">{unit}</span>}
      </div>
      {description && <p className="stat-description">{description}</p>}
    </Card>
  );
}
