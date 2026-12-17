import { FlaskConical } from 'lucide-react';
import { Badge } from './Badge';

export function SimulatedBadge() {
  return (
    <Badge>
      <FlaskConical size={12} aria-hidden="true" />
      Simulated
    </Badge>
  );
}
