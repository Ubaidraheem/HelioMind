import { Link } from 'react-router-dom';
import { useContext } from 'react';
import { ScenarioContext } from '../../app/scenario-context';
import { AlertCircle, ArrowUpRight, CheckCircle2 } from 'lucide-react';
import { z } from 'zod';
import { Card } from '../../design/primitives/Card';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import {
  grossSavings,
  strategyKeys,
  strategyLabels,
  type ComparisonSummary,
} from '../../lib/planning-api';

const number = (value: number) =>
  new Intl.NumberFormat('en', { maximumFractionDigits: 2, minimumFractionDigits: 2 }).format(value);
function Figure({ label, value }: { label: string; value: string }) {
  return (
    <div className="result-figure">
      <dt>{label}</dt>
      <dd>
        {value} <SimulatedBadge />
      </dd>
    </div>
  );
}
export function ResultSummary({ summary }: { summary: ComparisonSummary }) {
  const scenarios = useContext(ScenarioContext);
  const baseline = summary.results.baseline;
  const weather = z
    .looseObject({ fallback_reason: z.string().nullable() })
    .safeParse(summary.metadata.weather_provenance);
  const weatherFallback = weather.success ? weather.data.fallback_reason : null;
  return (
    <section className="result-summary" aria-labelledby="result-heading">
      {weatherFallback && weatherFallback !== 'offline_requested' && (
        <div className="notice" role="status">
          <p>
            Weather fallback — seeded synthetic weather was used because the online provider{' '}
            {weatherFallback === 'transport_error'
              ? 'could not be reached'
              : 'returned invalid data'}
            .
          </p>
        </div>
      )}
      <div className="section-header">
        <div>
          <span className="eyebrow">
            <CheckCircle2 size={15} aria-hidden="true" /> YOUR COMPARISON IS READY
          </span>
          <h2 id="result-heading" tabIndex={-1}>
            A clearer view of your energy day.
          </h2>
        </div>
        <Link
          to="/"
          className="button button-primary"
          onClick={() => {
            scenarios?.select('draft');
          }}
        >
          Open dashboard <ArrowUpRight size={16} aria-hidden="true" />
        </Link>
      </div>
      <p>
        Headline savings below use the occupancy-only Baseline’s gross bill. Negative savings remain
        visible.
      </p>
      <div className="result-grid">
        {strategyKeys.map((key) => {
          const result = summary.results[key];
          const savings = grossSavings(baseline, result);
          const matched =
            result.comfort_reference_gross_bill_savings?.amount !== null &&
            result.comfort_reference_gross_bill_savings !== null
              ? grossSavings(summary.results.comfort_matched_reference, result)
              : { amount: null, percent: null };
          return (
            <Card className="strategy-card" key={key} data-strategy={key}>
              <div className="section-header">
                <h3>{strategyLabels[key]}</h3>
                <SimulatedBadge />
              </div>
              {result.fallback && (
                <div className="notice" role="status">
                  <AlertCircle size={16} aria-hidden="true" />
                  <p>
                    Rules fallback —{' '}
                    {result.fallback_reason ?? 'Optimizer could not produce a verified plan.'}
                  </p>
                </div>
              )}
              {!result.valid_for_comparison && (
                <div className="notice" role="alert">
                  <p>Plan is infeasible; savings are unavailable. {result.issues.join(' ')}</p>
                </div>
              )}
              <dl>
                <Figure
                  label="Gross bill"
                  value={`${result.currency} ${number(result.gross_bill)}`}
                />
                <Figure
                  label="Occupied comfort"
                  value={
                    result.comfort_percentage === null
                      ? 'N/A — no occupied intervals'
                      : `${number(result.comfort_percentage)}%`
                  }
                />
                <Figure label="Unmet comfort" value={`${number(result.unmet_degree_hours)} °C·h`} />
                {key !== 'baseline' && (
                  <Figure
                    label="Savings vs occupancy-only Baseline (gross bill)"
                    value={
                      savings.amount === null
                        ? 'Unavailable'
                        : `${result.currency} ${number(savings.amount)}${savings.percent === null ? '' : ` (${number(savings.percent)}%)`}`
                    }
                  />
                )}
                <Figure
                  label="Savings vs comfort-matched reference (gross bill)"
                  value={
                    matched.amount === null
                      ? result.comfort_reference_gross_bill_savings?.reason ===
                        'comfort_not_matched'
                        ? 'Unavailable — comfort not matched'
                        : 'Unavailable'
                      : `${result.currency} ${number(matched.amount)}${matched.percent === null ? '' : ` (${number(matched.percent)}%)`}`
                  }
                />
              </dl>
              {result.inventory_credit !== 0 && (
                <div className="inventory-note">
                  <p>
                    Stored-energy inventory credit changes adjusted cost; it does not reduce the
                    gross bill.
                  </p>
                  <dl>
                    <Figure
                      label="Inventory credit"
                      value={`${result.currency} ${number(result.inventory_credit)}`}
                    />
                    <Figure
                      label="Adjusted cost"
                      value={`${result.currency} ${number(result.adjusted_cost)}`}
                    />
                  </dl>
                  {result.adjusted_cost < 0 && (
                    <p>
                      {result.negative_adjusted_cost_explanation ??
                        'A negative adjusted cost represents an inventory credit, not income.'}
                    </p>
                  )}
                </div>
              )}
            </Card>
          );
        })}
      </div>
      <p className="result-provenance">
        Simulated • Perfect-foresight weather •{' '}
        {summary.metadata.weather_source ?? 'Source unavailable'} • {summary.metadata.date} • Seed{' '}
        {String(summary.metadata.seed)} • {summary.metadata.mode?.replaceAll('_', ' ')} •
        Assumptions {summary.metadata.assumptions_version}.{' '}
        <Link to="/assumptions">Read assumptions</Link>
      </p>
    </section>
  );
}
