import { useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  XAxis,
  YAxis,
} from 'recharts';
import { AnalysisFrame, StrategySelect } from '../analysis/AnalysisFrame';
import { useAnalysis } from '../analysis/analysis-context';
import { number, timeLabel, type Analysis, type Strategy } from '../analysis/plan-data';
import { Card } from '../../design/primitives/Card';
import { Select } from '../../design/primitives/Select';
import { Slider } from '../../design/primitives/Slider';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { tokens } from '../../design/tokens';
import { Assumptions, Figure, RequestState } from './ExploreUI';
import { originalRequest, resilienceSchema, useExploreRequest, type Survival } from './explore-api';

const palette = [
  tokens.colors.supportBlue,
  tokens.colors.textAccent,
  tokens.colors.heading,
  tokens.colors.secondary,
];
function Charts({
  outcome,
  critical,
  comfort,
  data,
}: {
  outcome: Survival;
  critical: Survival;
  comfort: Survival;
  data: Analysis;
}) {
  const [elapsed, setElapsed] = useState(0);
  const end = outcome.timeline.at(-1)?.elapsed_hours ?? 0;
  const hour = Math.min(elapsed, end);
  const timeline = outcome.timeline.map((point) => ({
    hour: point.elapsed_hours,
    soc: point.battery_soc_percent,
    temperatures: data.site.zones.map((zone) => point.indoor_temperature_c[zone.id] ?? null),
  }));
  return (
    <Card className="analysis-card">
      <h2>Outage timeline</h2>
      <p>Elapsed time, battery charge and indoor temperatures. The table provides every sample.</p>
      {end > 0 && (
        <>
          <div>
            <Slider
              label="Inspect elapsed outage time"
              value={hour}
              min={0}
              max={end}
              step={0.25}
              unit="h"
              onChange={setElapsed}
            />
            <SimulatedBadge />
          </div>
          <div className="explore-pair">
            {(
              [
                ['Critical only', critical],
                ['Critical plus cooling', comfort],
              ] as const
            ).map(([label, service]) => (
              <p key={label}>
                {label} remaining {service.capped ? 'within tested horizon' : 'before service loss'}{' '}
                <Figure value={Math.max(0, service.survival_hours - hour)} unit="h" />
              </p>
            ))}
          </div>
        </>
      )}
      {timeline.some((point) => point.soc !== null) ? (
        <>
          <h3>
            Battery state of charge (%) <SimulatedBadge />
          </h3>
          <div aria-hidden="true">
            <ResponsiveContainer width="100%" height={150} minWidth={0}>
              <LineChart data={timeline} accessibilityLayer={false}>
                <CartesianGrid stroke={tokens.colors.border} />
                <XAxis dataKey="hour" type="number" domain={['dataMin', 'dataMax']} />
                <YAxis width={44} domain={[0, 100]} />
                <ReferenceLine x={hour} stroke={tokens.colors.heading} />
                <Line
                  dataKey="soc"
                  stroke={tokens.colors.battery}
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      ) : (
        <p>No installed battery.</p>
      )}
      <h3>
        Indoor temperatures (°C) <SimulatedBadge />
      </h3>
      <div className="chart-legend">
        {data.site.zones.map((zone, index) => (
          <span key={zone.id}>
            <i style={{ backgroundColor: palette[index % palette.length] }} />
            {zone.name}
          </span>
        ))}
      </div>
      <div aria-hidden="true">
        <ResponsiveContainer width="100%" height={185} minWidth={0}>
          <LineChart data={timeline} accessibilityLayer={false}>
            <CartesianGrid stroke={tokens.colors.border} />
            <XAxis dataKey="hour" type="number" domain={['dataMin', 'dataMax']} />
            <YAxis
              width={44}
              domain={['dataMin - 1', 'dataMax + 1']}
              tickFormatter={(value: number) => number.format(value)}
            />
            <ReferenceLine x={hour} stroke={tokens.colors.heading} />
            {data.site.zones.map((zone, index) => (
              <Line
                key={zone.id}
                dataKey={`temperatures[${String(index)}]`}
                stroke={palette[index % palette.length] ?? tokens.colors.heading}
                strokeWidth={2}
                strokeDasharray={index === 0 ? '0' : `${String(index + 2)} 3`}
                dot={false}
                isAnimationActive={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
      <details>
        <summary>Read all outage samples</summary>
        <div className="analysis-table">
          <table>
            <thead>
              <tr>
                <th>Elapsed</th>
                <th>Battery SOC</th>
                {data.site.zones.map((zone) => (
                  <th key={zone.id}>{zone.name}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {outcome.timeline.map((point) => (
                <tr key={point.timestamp}>
                  <th scope="row">
                    <Figure value={point.elapsed_hours} unit="h" />
                  </th>
                  <td>
                    <Figure value={point.battery_soc_percent} unit="%" />
                  </td>
                  {data.site.zones.map((zone) => (
                    <td key={zone.id}>
                      <Figure value={point.indoor_temperature_c[zone.id] ?? null} unit="°C" />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </Card>
  );
}
function Outage({ data, initialStrategy }: { data: Analysis; initialStrategy: Strategy }) {
  const [strategy, setStrategy] = useState(initialStrategy);
  const [start, setStart] = useState(76);
  const [duration, setDuration] = useState(24);
  const [view, setView] = useState('critical_and_cooling');
  const result = useExploreRequest(
    '/api/resilience',
    resilienceSchema,
    JSON.stringify({
      request: originalRequest(data),
      strategy,
      start_interval: start,
      duration_intervals: duration,
    }),
    200,
  );
  const tz = data.site.location.timezone;
  return (
    <>
      <Card className="analysis-card">
        <h2>Configure the outage</h2>
        <div className="explore-grid">
          <StrategySelect label="Starting plan" value={strategy} onChange={setStrategy} />
          <Select
            label="Outage start"
            value={String(start)}
            onChange={(event) => {
              setStart(Number(event.currentTarget.value));
            }}
          >
            {data.plans[strategy].intervals.map((row, index) => (
              <option key={row.starts_at} value={index}>
                {timeLabel(row.starts_at, tz)}
              </option>
            ))}
          </Select>
          <div>
            <Slider
              label="Outage duration"
              value={duration / 4}
              min={0.25}
              max={24}
              step={0.25}
              unit="h"
              onChange={(value) => {
                setDuration(value * 4);
              }}
            />
            <SimulatedBadge />
          </div>
        </div>
      </Card>
      <RequestState {...result} />
      {result.data && (
        <div className={result.stale ? 'previous-result' : ''} aria-busy={result.loading}>
          {result.stale && <p className="analysis-notice">Showing the previous outage.</p>}
          <p className="analysis-notice">
            Simulated outage horizon <Figure value={result.data.simulated_hours} unit="h" /> of{' '}
            <Figure value={result.data.requested_hours} unit="h" /> requested.
          </p>
          <div className="explore-pair">
            {(
              [
                ['Critical loads only', result.data.critical_only],
                ['Critical loads plus cooling', result.data.critical_and_cooling],
              ] as const
            ).map(([label, outcome]) => (
              <Card key={label} className="analysis-card">
                <h2>{label}</h2>
                <strong className="survival-value">
                  <Figure value={outcome.survival_hours} unit="h" />
                </strong>
                <p>
                  {outcome.capped
                    ? 'Survived the full simulated horizon'
                    : outcome.failure_at
                      ? 'Service loss recorded at ' + timeLabel(outcome.failure_at, tz)
                      : 'Service interrupted'}{' '}
                  <SimulatedBadge />
                </p>
                <p>{outcome.explanation}</p>
              </Card>
            ))}
          </div>
          <Select
            label="Timeline load level"
            value={view}
            onChange={(event) => {
              setView(event.currentTarget.value);
            }}
          >
            <option value="critical_and_cooling">Critical loads plus cooling</option>
            <option value="critical_only">Critical loads only</option>
          </Select>
          <Charts
            critical={result.data.critical_only}
            comfort={result.data.critical_and_cooling}
            outcome={
              view === 'critical_only'
                ? result.data.critical_only
                : result.data.critical_and_cooling
            }
            data={data}
          />
          <Assumptions data={result.data} />
        </div>
      )}
    </>
  );
}
export function Resilience() {
  const { data, strategy } = useAnalysis();
  return (
    <AnalysisFrame title="Resilience Simulator">
      {data && <Outage key={data.comparison.input_hash} data={data} initialStrategy={strategy} />}
    </AnalysisFrame>
  );
}
