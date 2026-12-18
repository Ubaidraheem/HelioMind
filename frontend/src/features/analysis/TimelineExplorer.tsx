import { useCallback, useMemo, useState, type CSSProperties } from 'react';
import { Card } from '../../design/primitives/Card';
import { Select } from '../../design/primitives/Select';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { AnalysisFrame, PlanNotice, StrategySelect } from './AnalysisFrame';
import { strategyName } from './analysis-labels';
import { useAnalysis } from './analysis-context';
import { DecisionExplainer } from './DecisionExplainer';
import { TimelineCharts } from './TimelineCharts';
import {
  applianceEnergy,
  comfortState,
  number,
  timeLabel,
  type Analysis,
  type Strategy,
} from './plan-data';

function Details({
  data,
  strategy,
  step,
  select,
}: {
  data: Analysis;
  strategy: Strategy;
  step: number;
  select: (step: number) => void;
}) {
  const plan = data.plans[strategy];
  const breakdown = useMemo(() => applianceEnergy(plan, data.site), [plan, data.site]);
  const times = useMemo(
    () => plan.intervals.map((row) => timeLabel(row.starts_at, data.site.location.timezone)),
    [plan, data.site.location.timezone],
  );
  const heatmap = useMemo(
    () =>
      data.site.zones.map((zone) => ({
        zone,
        states: plan.intervals.map((row) => comfortState(row, zone)),
      })),
    [plan, data.site],
  );
  return (
    <>
      <Card className="analysis-card" id="comfort-heatmap">
        <div className="chart-caption">
          <h2>Comfort heatmap</h2>
          <SimulatedBadge />
        </div>
        <p>{strategyName(strategy)} · End-of-interval temperature in occupied zones</p>
        <div className="chart-legend">
          {['Within band', 'Above band', 'Below band', 'Unoccupied', 'Missing'].map((label) => (
            <span key={label}>
              <i data-comfort={label} />
              {label}
            </span>
          ))}
        </div>
        <div className="comfort-hours" aria-hidden="true">
          <span>Room</span>
          <div>
            <span>00:00</span>
            <span>06:00</span>
            <span>12:00</span>
            <span>18:00</span>
            <span>24:00</span>
          </div>
        </div>
        {heatmap.map(({ zone, states }) => (
          <div className="heat-row" key={zone.id}>
            <span>{zone.name}</span>
            <div className="heat-cells" aria-hidden="true">
              {states.map((value, i) => (
                <span
                  key={i}
                  className={i === step ? 'heat-current' : ''}
                  data-comfort={value}
                  title={(times[i] ?? '') + ' · ' + value}
                  onClick={() => {
                    select(i);
                  }}
                />
              ))}
            </div>
            <span className="sr-only">
              {states.filter((value) => value === 'Within band').length} of{' '}
              {
                states.filter(
                  (value) =>
                    value === 'Within band' || value === 'Above band' || value === 'Below band',
                ).length
              }{' '}
              occupied intervals in band. Selected interval: {states[step]}.
            </span>
          </div>
        ))}
      </Card>
      <Card className="analysis-card" id="appliance-breakdown">
        <div className="chart-caption">
          <h2>Appliance energy breakdown</h2>
          <SimulatedBadge />
        </div>
        <p>{strategyName(strategy)} · Delivered electricity over the full day</p>
        {breakdown?.length ? (
          <div className="analysis-table">
            <table>
              <thead>
                <tr>
                  <th>Appliance</th>
                  <th>Zone</th>
                  <th>Delivered energy</th>
                </tr>
              </thead>
              <tbody>
                {breakdown.map((row) => (
                  <tr key={row.id}>
                    <th scope="row">{row.name}</th>
                    <td>{row.zone}</td>
                    <td>
                      <div className="breakdown-value">
                        <span>
                          {number.format(row.kwh)} kWh <SimulatedBadge />
                        </span>
                        <meter
                          aria-label={row.name + ' share of delivered load'}
                          min={0}
                          max={Math.max(plan.kpis.served_load_kwh, row.kwh, 1e-9)}
                          value={row.kwh}
                        />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>
            {breakdown
              ? 'No appliances recorded delivered energy.'
              : 'Appliance interval data is unavailable.'}
          </p>
        )}
      </Card>
    </>
  );
}

export default function TimelineExplorer() {
  const { data, strategy, changeStrategy } = useAnalysis();
  const [step, setStep] = useState(0);
  const [other, setOther] = useState<Strategy>('baseline');
  const [layout, setLayout] = useState('single');
  const select = useCallback((index: number) => {
    setStep(index);
  }, []);
  const secondary =
    other === strategy ? (strategy === 'baseline' ? 'optimizer' : 'baseline') : other;
  const comparing = layout !== 'single';
  const row = data?.plans[strategy].intervals[step];
  const readTime =
    data && row ? timeLabel(row.starts_at, data.site.location.timezone) : 'Unavailable';
  return (
    <AnalysisFrame title="Timeline Explorer">
      {data && (
        <>
          <div className="analysis-toolbar timeline-controls">
            <StrategySelect label="Strategy" value={strategy} onChange={changeStrategy} />
            <Select
              label="Chart view"
              value={layout}
              onChange={(event) => {
                setLayout(event.target.value);
              }}
            >
              <option value="single">Single strategy</option>
              <option value="overlay">Overlay</option>
              <option value="side">Side by side</option>
            </Select>
            {comparing && (
              <StrategySelect
                label="Compare with"
                value={secondary}
                exclude={strategy}
                onChange={setOther}
              />
            )}
          </div>
          <PlanNotice result={data.comparison.results[strategy]} />
          {comparing && <PlanNotice result={data.comparison.results[secondary]} />}
          <Card className="analysis-card timeline-scrubber">
            <label htmlFor="interval-scrubber">
              Interval <strong>{readTime}</strong> <SimulatedBadge />
            </label>
            <input
              id="interval-scrubber"
              type="range"
              min={0}
              max={95}
              step={1}
              value={step}
              aria-valuetext={readTime}
              onChange={(event) => {
                select(event.target.valueAsNumber);
              }}
            />
            <p className="analysis-detail">
              Use arrow keys or select a chart interval to inspect the decision.
            </p>
          </Card>
          <section aria-labelledby="decision-heading">
            <h2 id="decision-heading">Decision Explainer</h2>
            <div className={comparing ? 'analysis-split' : ''}>
              <DecisionExplainer row={row} site={data.site} label={strategyName(strategy)} />
              {comparing && (
                <DecisionExplainer
                  row={data.plans[secondary].intervals[step]}
                  site={data.site}
                  label={strategyName(secondary)}
                />
              )}
            </div>
          </section>
          <Card className="analysis-card timeline-chart-card">
            <div className="chart-caption">
              <h2>24-hour power and comfort</h2>
              <SimulatedBadge />
            </div>
            <div className="chart-legend">
              <span>
                <i className="band-off" />
                Off-peak
              </span>
              <span>
                <i className="band-shoulder" />
                Shoulder
              </span>
              <span>
                <i className="band-peak" />
                Peak
              </span>
            </div>
            <div
              className={
                layout === 'side' ? 'analysis-split timeline-chart-cursor' : 'timeline-chart-cursor'
              }
              style={{ '--interval-fraction': (step + 0.5) / 96 } as CSSProperties}
            >
              <TimelineCharts
                data={data}
                primary={strategy}
                overlay={layout === 'overlay' ? secondary : undefined}
                select={select}
              />
              {layout === 'side' && (
                <TimelineCharts data={data} primary={secondary} select={select} />
              )}
            </div>
          </Card>
          <Details data={data} strategy={strategy} step={step} select={select} />
        </>
      )}
    </AnalysisFrame>
  );
}
