import { lazy, Suspense } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { Stat } from '../../design/primitives/Stat';
import { Card } from '../../design/primitives/Card';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { grossSavings } from '../../lib/planning-api';
import { AnalysisFrame, PlanNotice, StrategySelect } from './AnalysisFrame';
import { useAnalysis } from './analysis-context';
import { number, timeLabel } from './plan-data';

const DashboardRelease = lazy(() => import('../reports/DashboardRelease'));

export default function CommandCenter() {
  const { data, strategy, changeStrategy } = useAnalysis();
  const reduced = useReducedMotion();
  const content = (() => {
    if (!data) return null;
    const { comparison, plans, site } = data;
    const result = comparison.results[strategy];
    const baseline = comparison.results.baseline;
    const plan = plans[strategy];
    const savings = grossSavings(baseline, result);
    const comparable = result.valid_for_comparison && baseline.valid_for_comparison;
    const cards = [
      {
        label: 'Gross-bill savings',
        value: savings.amount,
        unit: result.currency,
        description:
          savings.percent === null
            ? 'Against the occupancy-only Baseline'
            : number.format(savings.percent) + '% vs occupancy-only Baseline',
      },
      {
        label: 'Peak grid energy avoided',
        value: comparable ? baseline.peak_hour_grid_kwh - result.peak_hour_grid_kwh : null,
        unit: 'kWh',
        description: 'Against the occupancy-only Baseline',
      },
      {
        label: 'Solar self-consumption',
        value: plan.kpis.solar_self_consumption_percent,
        unit: '%',
        description: 'Direct use and battery charging',
      },
      {
        label: 'Occupied comfort',
        value: result.comfort_percentage,
        unit: '%',
        description: 'Occupied intervals within the comfort band',
      },
      {
        label: 'Unmet comfort',
        value: result.unmet_degree_hours,
        unit: '°C·h',
        description: 'Deviation summed over occupied intervals',
      },
      {
        label: 'CO₂ avoided',
        value: comparable ? plans.baseline.kpis.grid_carbon_kg - plan.kpis.grid_carbon_kg : null,
        unit: 'kg',
        description: 'Grid emissions vs occupancy-only Baseline',
      },
    ];
    const first = plan.intervals[0];
    return (
      <>
        <div className="analysis-toolbar">
          <StrategySelect label="Strategy" value={strategy} onChange={changeStrategy} />
          <Link className="button button-secondary" to="/timeline">
            Explore timeline
          </Link>
        </div>
        <PlanNotice result={result} />
        <div className="kpi-grid">
          {cards.map((card, index) => (
            <motion.div
              key={strategy + String(index) + comparison.input_hash}
              initial={reduced ? false : { opacity: 0.65, y: 5 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: reduced ? 0 : 0.18 }}
            >
              <Stat
                label={card.label}
                value={card.value === null ? 'N/A' : number.format(card.value)}
                {...(card.value === null ? {} : { unit: card.unit })}
                description={card.description}
                emphasis={index === 0}
              />
            </motion.div>
          ))}
        </div>
        <Card className="analysis-card">
          <h2>Bill and battery inventory</h2>
          <dl className="analysis-numbers">
            {[
              ['Gross bill', result.gross_bill],
              ['Inventory credit', result.inventory_credit],
              ['Adjusted cost', result.adjusted_cost],
            ].map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>
                  {result.currency} {number.format(Number(value))} <SimulatedBadge />
                </dd>
              </div>
            ))}
          </dl>
          <p>
            Adjusted cost subtracts the value of stored energy from the gross bill.{' '}
            {result.negative_adjusted_cost_explanation}
          </p>
        </Card>
        {first && (
          <Card className="analysis-card">
            <h2>Plan at {timeLabel(first.starts_at, site.location.timezone)}</h2>
            <p>{first.explanation ?? 'The interval explanation is unavailable.'}</p>
            <dl className="analysis-numbers">
              {[
                ['Solar', first.solar_potential_kw],
                ['Battery discharge', first.battery_discharge_kw],
                ['Grid import', first.grid_to_load_kw + first.grid_to_battery_kw],
              ].map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>
                    {number.format(Number(value))} kW <SimulatedBadge />
                  </dd>
                </div>
              ))}
              {first.zones.map((zone) => (
                <div key={zone.zone_id}>
                  <dt>
                    {site.zones.find((item) => item.id === zone.zone_id)?.name ?? zone.zone_id}
                  </dt>
                  <dd>
                    {number.format(zone.indoor_temperature_c)} °C <SimulatedBadge />
                  </dd>
                </div>
              ))}
            </dl>
            <p>
              {comparison.metadata.weather_source} weather ·{' '}
              {comparison.metadata.assumptions_version}
            </p>
          </Card>
        )}
        <Suspense fallback={<p role="status">Loading alerts and projections…</p>}>
          <DashboardRelease data={data} strategy={strategy} key={comparison.input_hash} />
        </Suspense>
      </>
    );
  })();
  return <AnalysisFrame title="Command Center">{content}</AnalysisFrame>;
}
