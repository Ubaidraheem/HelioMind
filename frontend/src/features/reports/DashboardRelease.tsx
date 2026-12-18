import { useState } from 'react';
import { z } from 'zod';
import { Button } from '../../design/primitives/Button';
import { Card } from '../../design/primitives/Card';
import { Figure, RequestState } from '../explore/ExploreUI';
import { originalRequest, useExploreRequest } from '../explore/explore-api';
import { timeLabel, type Analysis, type Strategy } from '../analysis/plan-data';

const period = z.object({
  estimated_days: z.number(),
  baseline_gross_bill: z.number(),
  rules_gross_bill: z.number(),
  gross_bill_savings: z.number().nullable(),
});
const projections = z.object({
  currency: z.string(),
  week: period,
  month: period,
  assumptions: z.array(z.string()),
  days: z.array(
    z.object({
      date: z.string(),
      source: z.string(),
      baseline_gross_bill: z.number(),
      rules_gross_bill: z.number(),
      rules_unmet_degree_hours: z.number(),
      feasible: z.boolean(),
    }),
  ),
});

function planAlerts(data: Analysis, strategy: Strategy) {
  const plan = data.plans[strategy];
  const result = data.comparison.results[strategy];
  const peak = plan.intervals.findIndex(
    (item, index) =>
      item.tariff_kind === 'peak' && index > 0 && plan.intervals[index - 1]?.tariff_kind !== 'peak',
  );
  const preceding = peak > 0 ? plan.intervals[peak - 1] : undefined;
  const low = preceding?.battery_soc_percent;
  const risk = plan.intervals.find((row) =>
    row.zones.some((reading) => {
      const zone = data.site.zones.find((item) => item.id === reading.zone_id);
      return (
        reading.occupied &&
        zone !== undefined &&
        reading.indoor_temperature_c >= zone.comfort.maximum_c - 0.5
      );
    }),
  );
  const weather = z
    .object({ cloud_cover_percent: z.array(z.number()), irradiance_w_m2: z.array(z.number()) })
    .safeParse(data.inputs.weather);
  const daylight = weather.success
    ? weather.data.cloud_cover_percent
        .slice(0, 96)
        .filter((_, i) => (weather.data.irradiance_w_m2[i] ?? 0) > 0)
    : [];
  const cloudy = daylight.length
    ? daylight.reduce((total, value) => total + value, 0) / daylight.length
    : null;
  return {
    low:
      low !== null && low !== undefined && low < Math.max(30, data.site.battery.reserve_soc_percent)
        ? low
        : null,
    risk: risk ? timeLabel(risk.starts_at, data.site.location.timezone) : null,
    unmet: result.unmet_degree_hours,
    fallback: data.comparison.results.optimizer.fallback,
    cloudy,
    cloudAlert: cloudy !== null && cloudy >= 60,
  };
}
export default function DashboardRelease({
  data,
  strategy,
}: {
  data: Analysis;
  strategy: Strategy;
}) {
  const [body, setBody] = useState<string | null>(null);
  const response = useExploreRequest('/api/projections', projections, body);
  const alerts = planAlerts(data, strategy);
  return (
    <>
      <Card className="analysis-card" id="alerts-center">
        <h2>Alerts center</h2>
        {!alerts.risk &&
          alerts.low === null &&
          alerts.unmet === 0 &&
          !alerts.fallback &&
          !alerts.cloudAlert && <p>No alerts for this strategy.</p>}
        {alerts.low !== null && (
          <p className="analysis-notice">
            Low battery before the first peak period <Figure value={alerts.low} unit="%" />
          </p>
        )}
        {alerts.risk && (
          <p className="analysis-notice">
            Occupied temperature approaches or exceeds its ceiling from {alerts.risk}.
          </p>
        )}
        {alerts.unmet > 0 && (
          <p className="analysis-notice">
            Unmet occupied comfort <Figure value={alerts.unmet} unit="°C·h" />
          </p>
        )}
        {alerts.fallback && (
          <p className="analysis-notice">Optimizer fallback used. Rules produced this plan.</p>
        )}
        {alerts.cloudy !== null && (
          <p className={alerts.cloudAlert ? 'analysis-notice' : ''}>
            {alerts.cloudAlert ? 'High forecast cloud cover' : 'Mean daylight forecast cloud cover'}{' '}
            <Figure value={alerts.cloudy} unit="%" />
          </p>
        )}
      </Card>
      <Card className="analysis-card">
        <h2>Seven-day and monthly projections</h2>
        <p>
          Estimated gross bills from simulated days. The monthly figure weights the seven samples by
          calendar weekday. Results use Rules and the occupancy-only Baseline.
        </p>
        <Button
          disabled={response.loading}
          onClick={() => {
            const request = JSON.stringify(originalRequest(data));
            if (body === request) response.retry();
            else setBody(request);
          }}
        >
          Run projections
        </Button>
        <RequestState {...response} />
        {response.data && (
          <>
            <div className="explore-pair">
              {(
                [
                  ['Seven simulated days', response.data.week],
                  ['Calendar month estimate', response.data.month],
                ] as const
              ).map(([title, item]) => (
                <Card key={title} className="analysis-card">
                  <h3>{title}</h3>
                  <p>
                    Baseline gross bill{' '}
                    <Figure value={item.baseline_gross_bill} unit={response.data?.currency ?? ''} />
                  </p>
                  <p>
                    Rules gross bill{' '}
                    <Figure value={item.rules_gross_bill} unit={response.data?.currency ?? ''} />
                  </p>
                  <p>
                    Estimated savings{' '}
                    <Figure value={item.gross_bill_savings} unit={response.data?.currency ?? ''} />
                  </p>
                </Card>
              ))}
            </div>
            <ul className="explore-assumptions">
              {response.data.assumptions.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
            <details>
              <summary>Inspect the simulated days</summary>
              <div className="analysis-table">
                <table>
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Weather</th>
                      <th>Rules gross bill</th>
                      <th>Unmet comfort</th>
                    </tr>
                  </thead>
                  <tbody>
                    {response.data.days.map((day) => (
                      <tr key={day.date}>
                        <th scope="row">{day.date}</th>
                        <td>{day.source}</td>
                        <td>
                          <Figure
                            value={day.rules_gross_bill}
                            unit={response.data?.currency ?? ''}
                          />
                        </td>
                        <td>
                          <Figure value={day.rules_unmet_degree_hours} unit="°C·h" />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </>
        )}
      </Card>
    </>
  );
}
