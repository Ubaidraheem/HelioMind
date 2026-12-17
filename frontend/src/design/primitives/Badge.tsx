import type { ReactNode } from 'react';

export function Badge({
  children,
  tone = 'neutral',
}: {
  children: ReactNode;
  tone?: 'neutral' | 'solar' | 'battery' | 'peak';
}) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
