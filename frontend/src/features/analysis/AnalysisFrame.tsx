import { useEffect, useRef, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { useAnalysis } from './analysis-context';
import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { EmptyState } from '../../design/primitives/EmptyState';
import { Skeleton } from '../../design/primitives/Skeleton';
import { Select } from '../../design/primitives/Select';
import { modes, modeSchema } from '../../lib/domain';
import { strategyKeys, type Comparison } from '../../lib/planning-api';
import type { Strategy } from './plan-data';
import './analysis.css';

import { strategyLabels } from './analysis-labels';
export function StrategySelect({
  label,
  value,
  onChange,
  exclude,
}: {
  label: string;
  value: Strategy;
  onChange: (value: Strategy) => void;
  exclude?: Strategy;
}) {
  return (
    <Select
      label={label}
      value={value}
      onChange={(e) => {
        const selected = strategyKeys.find((key) => key === e.target.value);
        if (selected) onChange(selected);
      }}
    >
      {strategyKeys
        .filter((key) => key !== exclude)
        .map((key) => (
          <option key={key} value={key}>
            {strategyLabels[key]}
          </option>
        ))}
    </Select>
  );
}
export function PlanNotice({ result }: { result: Comparison['results'][Strategy] }) {
  return (
    <>
      {result.fallback && (
        <p className="analysis-notice" role="status">
          Optimizer used Rules fallback. {result.fallback_reason}
        </p>
      )}
      {!result.valid_for_comparison && (
        <p className="analysis-notice" role="status">
          This plan is infeasible. Savings comparisons are unavailable.
        </p>
      )}
    </>
  );
}
export function AnalysisFrame({
  title,
  children,
  showWithoutPlan = false,
}: {
  title: string;
  children: ReactNode;
  showWithoutPlan?: boolean;
}) {
  const { data, loading, error, retry, mode, changeMode, name } = useAnalysis();
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);
  return (
    <div className="analysis-page">
      <header className="analysis-header">
        <div>
          <h1 ref={heading} tabIndex={-1}>
            {title}
          </h1>
          {name && <h2>{name}</h2>}
          {data?.comparison.metadata.date && <p>{data.comparison.metadata.date}</p>}
        </div>
        {mode && (
          <Select
            label="Decision mode"
            value={mode}
            disabled={loading}
            onChange={(e) => {
              const parsed = modeSchema.safeParse(e.target.value);
              if (parsed.success) changeMode(parsed.data);
            }}
          >
            {modes.map((value) => (
              <option key={value} value={value}>
                {value
                  .split('_')
                  .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
                  .join(' ')}
              </option>
            ))}
          </Select>
        )}
      </header>
      {loading ? (
        <Card className="analysis-card" aria-busy="true">
          <p role="status">Loading simulated comparison…</p>
          <Skeleton className="analysis-skeleton" />
        </Card>
      ) : error ? (
        <Card className="analysis-card">
          <p role="alert">{error}</p>
          <Button onClick={retry}>Retry comparison</Button> <Link to="/setup">Open Setup</Link>
        </Card>
      ) : data || showWithoutPlan ? (
        children
      ) : (
        <Card>
          <EmptyState
            title="Run your first comparison"
            description="Complete Setup to see your simulated energy plan."
            action={
              <Link className="button button-primary" to="/setup">
                Open Setup
              </Link>
            }
          />
        </Card>
      )}
    </div>
  );
}
