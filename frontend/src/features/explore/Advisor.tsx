import { useState, type FormEvent } from 'react';
import { AnalysisFrame } from '../analysis/AnalysisFrame';
import { useAnalysis } from '../analysis/analysis-context';
import type { Analysis } from '../analysis/plan-data';
import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { Assumptions, Figure, RequestState } from './ExploreUI';
import { defaultsSchema, originalRequest, useExploreRequest, type Economics } from './explore-api';
import { z } from 'zod';
import { useAdvisorStream } from './advisor-stream';

const statuses = {
  payback: 'Discounted payback',
  none_negative_savings: 'No payback: annual gross-bill savings are negative.',
  none_zero_savings: 'No payback: annual gross-bill savings are zero.',
  none_within_horizon: 'No payback within the analysis horizon.',
  infeasible: 'Payback unavailable because a sample plan was infeasible.',
};
const seasons = ['January', 'April', 'July', 'October'] as const;
function Inputs({ data, defaults }: { data: Analysis; defaults: z.infer<typeof defaultsSchema> }) {
  const [body, setBody] = useState<string | null>(null);
  const result = useAdvisorStream(body);
  const currency = data.site.tariff.currency;
  const costs = defaults.economics;
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const numeric = (key: string) => Number(fields.get(key));
    const economics: Economics = {
      solar_price_per_kw: numeric('solar_cost'),
      battery_price_per_kwh: numeric('battery_cost'),
      discount_rate: numeric('discount') / 100,
      annual_degradation: numeric('degradation') / 100,
      analysis_years: numeric('years'),
      season_day_weights: [numeric('days0'), numeric('days1'), numeric('days2'), numeric('days3')],
      season_mean_c: [numeric('mean0'), numeric('mean1'), numeric('mean2'), numeric('mean3')],
    };
    const options = defaults.options
      .map((_, i) => ({
        solar_kw: numeric('solar' + String(i)),
        battery_kwh: numeric('battery' + String(i)),
      }))
      .filter((option) => option.solar_kw > 0 || option.battery_kwh > 0);
    const request = JSON.stringify({ request: originalRequest(data), options, economics });
    if (body === request) result.retry();
    else setBody(request);
  }
  return (
    <>
      <Card className="analysis-card">
        <h2>Equipment prices and annualization</h2>
        <p>
          Simulated estimates under perfect-foresight weather likely overstate real-world savings.
          Enter installed prices in {currency}.
        </p>
        <form className="advisor-form" onSubmit={submit}>
          <div className="explore-grid">
            {(
              [
                [
                  'solar_cost',
                  'Installed solar (' + currency + '/kW)',
                  currency === 'PKR' ? costs.solar_price_per_kw : undefined,
                  0,
                  undefined,
                  'any',
                ],
                [
                  'battery_cost',
                  'Installed battery (' + currency + '/kWh)',
                  currency === 'PKR' ? costs.battery_price_per_kwh : undefined,
                  0,
                  undefined,
                  'any',
                ],
                ['discount', 'Discount rate (%)', costs.discount_rate * 100, 0, 100, 'any'],
                [
                  'degradation',
                  'Annual savings degradation (%)',
                  costs.annual_degradation * 100,
                  0,
                  100,
                  'any',
                ],
                ['years', 'Analysis horizon (years)', costs.analysis_years, 1, 50, 1],
              ] as const
            ).map(([name, label, value, min, max, step]) => (
              <label key={name}>
                {label}
                <input
                  name={name}
                  type="number"
                  defaultValue={value}
                  required
                  min={min}
                  max={max}
                  step={step}
                />
              </label>
            ))}
          </div>
          <details>
            <summary>Representative days and equipment options</summary>
            <div className="explore-grid">
              {seasons.map((season, index) => (
                <fieldset key={season}>
                  <legend>{season} 15</legend>
                  <label>
                    Represented days
                    <input
                      name={'days' + String(index)}
                      type="number"
                      required
                      min={0.01}
                      step="any"
                      defaultValue={costs.season_day_weights[index]}
                    />
                  </label>
                  <label>
                    Mean outdoor temperature (°C)
                    <input
                      name={'mean' + String(index)}
                      type="number"
                      required
                      min={-60}
                      max={65}
                      step="any"
                      defaultValue={costs.season_mean_c[index]}
                    />
                  </label>
                </fieldset>
              ))}
            </div>
            <p>Set both additions to zero to exclude an option.</p>
            <div className="explore-grid">
              {defaults.options.map((option, index) => (
                <fieldset key={index}>
                  <legend>Option {index + 1}</legend>
                  <label>
                    Added solar (kW)
                    <input
                      name={'solar' + String(index)}
                      type="number"
                      required
                      min={0}
                      max={10000}
                      step="any"
                      defaultValue={option.solar_kw}
                    />
                  </label>
                  <label>
                    Added battery (kWh)
                    <input
                      name={'battery' + String(index)}
                      type="number"
                      required
                      min={0}
                      max={10000}
                      step="any"
                      defaultValue={option.battery_kwh}
                    />
                  </label>
                </fieldset>
              ))}
            </div>
          </details>
          <Button type="submit" disabled={result.loading}>
            Estimate payback
          </Button>
        </form>
      </Card>
      <RequestState {...result} loading={result.loading && !result.data} />
      {result.loading && result.data && !result.stale && (
        <p role="status">
          Options ready {result.data.options.length} of {result.data.total_options}{' '}
          <SimulatedBadge />
        </p>
      )}
      {result.data && (
        <div className={result.stale ? 'previous-result' : ''} aria-busy={result.loading}>
          <h2>Options ranked by discounted payback</h2>
          <div className="explore-grid">
            {result.data.options.map((option, index) => {
              const settings = result.data?.economics ?? costs;
              return (
                <Card className="analysis-card" key={index}>
                  <h3>
                    <Figure value={option.upgrade.solar_kw} unit="kW solar" /> +{' '}
                    <Figure value={option.upgrade.battery_kwh} unit="kWh battery" />
                  </h3>
                  <dl className="advisor-metrics">
                    <div>
                      <dt>Installed cost</dt>
                      <dd>
                        <Figure value={option.investment} unit={currency} />
                      </dd>
                    </div>
                    <div>
                      <dt>Estimated annual gross-bill savings</dt>
                      <dd>
                        <Figure value={option.annual_savings} unit={currency + '/year'} />
                      </dd>
                    </div>
                    <div>
                      <dt>Simple payback</dt>
                      <dd>
                        {option.simple_payback_years === null ? (
                          'No payback'
                        ) : (
                          <Figure value={option.simple_payback_years} unit="years" />
                        )}
                      </dd>
                    </div>
                    <div>
                      <dt>{statuses[option.payback_status]}</dt>
                      {option.discounted_payback_years !== null && (
                        <dd>
                          <Figure value={option.discounted_payback_years} unit="years" />
                        </dd>
                      )}
                    </div>
                  </dl>
                  <p>
                    Discount <Figure value={settings.discount_rate * 100} unit="%" /> · Annual
                    degradation <Figure value={settings.annual_degradation * 100} unit="%" /> ·
                    Horizon <Figure value={settings.analysis_years} unit="years" />.
                  </p>
                  <p>
                    Solar <Figure value={settings.solar_price_per_kw} unit={currency + '/kW'} /> ·
                    Storage{' '}
                    <Figure value={settings.battery_price_per_kwh} unit={currency + '/kWh'} />.
                  </p>
                  <p>
                    Four synthetic days represent{' '}
                    <Figure
                      value={settings.season_day_weights.reduce((sum, value) => sum + value, 0)}
                      unit="days"
                    />{' '}
                    with perfect foresight.
                  </p>
                  <details>
                    <summary>See seasonal bills and comfort</summary>
                    <div className="analysis-table">
                      <table>
                        <thead>
                          <tr>
                            <th>Day</th>
                            <th>Days</th>
                            <th>Current bill</th>
                            <th>Upgraded bill</th>
                            <th>Occupied comfort</th>
                          </tr>
                        </thead>
                        <tbody>
                          {option.days.map((day) => (
                            <tr key={day.metadata.date}>
                              <th scope="row">
                                {day.metadata.date} <SimulatedBadge />
                              </th>
                              <td>
                                <Figure value={day.represented_days} />
                              </td>
                              <td>
                                <Figure value={day.original_gross_bill} unit={currency} />
                              </td>
                              <td>
                                <Figure value={day.upgraded_gross_bill} unit={currency} />
                              </td>
                              <td>
                                <Figure value={day.original_comfort_percentage} unit="%" /> →{' '}
                                <Figure value={day.upgraded_comfort_percentage} unit="%" />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>
                </Card>
              );
            })}
          </div>
          <Assumptions data={result.data} />
        </div>
      )}
    </>
  );
}
export function Advisor() {
  const { data } = useAnalysis();
  const defaults = useExploreRequest('/api/advisor/defaults', defaultsSchema, data ? 'GET' : null);
  return (
    <AnalysisFrame title="Investment Advisor">
      {data && (
        <>
          <RequestState {...defaults} />
          {defaults.data && (
            <Inputs data={data} defaults={defaults.data} key={data.comparison.input_hash} />
          )}
        </>
      )}
    </AnalysisFrame>
  );
}
