import { useEffect, useState } from 'react';
import { AnalysisFrame } from '../analysis/AnalysisFrame';
import { useAnalysis } from '../analysis/analysis-context';
import type { Analysis } from '../analysis/plan-data';
import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { Select } from '../../design/primitives/Select';
import { Slider } from '../../design/primitives/Slider';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { Assumptions, Figure, RequestState } from './ExploreUI';
import { originalRequest, useExploreRequest, whatIfSchema } from './explore-api';

type Changes = {
  battery_kwh?: number;
  solar_kw?: number;
  peak_price?: number;
  comfort?: Analysis['site']['zones'][number]['comfort'];
};
const metrics = [
  ['gross_bill', 'Gross bill', 'money'],
  ['inventory_credit', 'Inventory credit', 'money'],
  ['adjusted_cost', 'Adjusted cost', 'money'],
  ['comfort_percentage', 'Occupied comfort', '%'],
  ['unmet_degree_hours', 'Unmet comfort', '°C·h'],
  ['peak_hour_grid_kwh', 'Peak grid energy', 'kWh'],
  ['battery_cycles', 'Battery cycles', 'cycles'],
] as const;
function Lab({
  data,
  initialStrategy,
}: {
  data: Analysis;
  initialStrategy: 'optimizer' | 'rules';
}) {
  const [changes, setChanges] = useState<Changes>({});
  const [strategy, setStrategy] = useState(initialStrategy);
  const [moving, setMoving] = useState(false);
  const effectiveStrategy = moving ? 'rules' : strategy;
  useEffect(() => {
    if (!moving) return;
    const release = () => {
      setMoving(false);
    };
    window.addEventListener('pointerup', release);
    window.addEventListener('pointercancel', release);
    window.addEventListener('keyup', release);
    window.addEventListener('blur', release);
    return () => {
      window.removeEventListener('pointerup', release);
      window.removeEventListener('pointercancel', release);
      window.removeEventListener('keyup', release);
      window.removeEventListener('blur', release);
    };
  }, [moving]);

  const peak = Math.max(
    0,
    ...[...data.site.tariff.weekday, ...data.site.tariff.weekend]
      .filter((period) => period.kind === 'peak')
      .map((period) => period.price_per_kwh),
  );
  const band = changes.comfort ?? data.site.zones[0]?.comfort;
  const result = useExploreRequest(
    '/api/whatif',
    whatIfSchema,
    JSON.stringify({
      request: originalRequest(data),
      strategy: effectiveStrategy,
      overrides: changes,
    }),
    moving ? 100 : 250,
  );
  const currency = data.site.tariff.currency;
  return (
    <>
      <Card
        className="analysis-card"
        onPointerDownCapture={(event) => {
          if (event.target instanceof HTMLInputElement && event.target.type === 'range')
            setMoving(true);
        }}
        onKeyDownCapture={(event) => {
          if (
            event.target instanceof HTMLInputElement &&
            event.target.type === 'range' &&
            [
              'ArrowLeft',
              'ArrowRight',
              'ArrowUp',
              'ArrowDown',
              'Home',
              'End',
              'PageUp',
              'PageDown',
            ].includes(event.key)
          )
            setMoving(true);
        }}
      >
        <div className="explore-heading">
          <h2>Change one input or combine changes</h2>
          <Button
            variant="secondary"
            onClick={() => {
              setChanges({});
            }}
          >
            Reset changes
          </Button>
        </div>
        <Select
          label="Strategy to rerun"
          value={strategy}
          onChange={(e) => {
            setStrategy(e.currentTarget.value === 'rules' ? 'rules' : 'optimizer');
          }}
        >
          <option value="rules">Rules</option>
          <option value="optimizer">Optimizer</option>
        </Select>
        <div className="explore-grid">
          <div>
            <Slider
              label="Battery capacity"
              value={changes.battery_kwh ?? data.site.battery.capacity_kwh}
              min={0}
              max={Math.max(30, Math.ceil(data.site.battery.capacity_kwh * 2))}
              step={0.5}
              unit="kWh"
              onChange={(battery_kwh) => {
                setChanges((old) => ({ ...old, battery_kwh }));
              }}
            />
            <SimulatedBadge />
          </div>
          <div>
            <Slider
              label="Solar capacity"
              value={changes.solar_kw ?? data.site.solar.capacity_kw}
              min={0}
              max={Math.max(20, Math.ceil(data.site.solar.capacity_kw * 2))}
              step={0.5}
              unit="kW"
              onChange={(solar_kw) => {
                setChanges((old) => ({ ...old, solar_kw }));
              }}
            />
            <SimulatedBadge />
          </div>
          <div>
            <Slider
              label="Peak price"
              value={changes.peak_price ?? peak}
              min={0}
              max={Math.max(150, Math.ceil(peak * 2))}
              step={1}
              unit={currency + '/kWh'}
              onChange={(peak_price) => {
                setChanges((old) => ({ ...old, peak_price }));
              }}
            />
            <SimulatedBadge />
          </div>
        </div>
        <p>
          Before editing, peak price shows the highest existing peak price. An edit sets all weekday
          and weekend peak prices to the chosen value.
        </p>
        {band && (
          <>
            <h3>Comfort band for all rooms</h3>
            <p>
              Each room keeps its original band until you move a comfort control. The controls start
              with the first room’s band.
            </p>
            <div className="explore-grid">
              <div>
                <Slider
                  label="Lower comfort limit"
                  value={band.minimum_c}
                  min={Math.min(15, band.minimum_c)}
                  max={band.preferred_c}
                  step={0.5}
                  unit="°C"
                  onChange={(minimum_c) => {
                    setChanges((old) => ({ ...old, comfort: { ...band, minimum_c } }));
                  }}
                />
                <SimulatedBadge />
              </div>
              <div>
                <Slider
                  label="Preferred setpoint"
                  value={band.preferred_c}
                  min={band.minimum_c}
                  max={band.maximum_c}
                  step={0.5}
                  unit="°C"
                  onChange={(preferred_c) => {
                    setChanges((old) => ({ ...old, comfort: { ...band, preferred_c } }));
                  }}
                />
                <SimulatedBadge />
              </div>
              <div>
                <Slider
                  label="Upper comfort limit"
                  value={band.maximum_c}
                  min={band.preferred_c}
                  max={Math.max(40, band.maximum_c)}
                  step={0.5}
                  unit="°C"
                  onChange={(maximum_c) => {
                    setChanges((old) => ({ ...old, comfort: { ...band, maximum_c } }));
                  }}
                />
                <SimulatedBadge />
              </div>
            </div>
          </>
        )}
      </Card>
      {strategy === 'optimizer' && (
        <p className="analysis-notice">
          Rules previews slider movement. Release to run Optimizer. Each result names the strategy
          that produced it.
        </p>
      )}
      <RequestState {...result} />
      {result.data && (
        <div className={result.stale ? 'previous-result' : ''} aria-busy={result.loading}>
          {result.stale && <p className="analysis-notice">Showing the previous calculation.</p>}
          {Object.entries(result.data.results).map(([key, current]) => {
            const original = result.data?.original[key];
            const delta = result.data?.deltas[key];
            if (!original || !delta) return null;
            return (
              <Card key={key} className="analysis-card explore-result">
                <h2>{key === 'baseline' ? 'Baseline' : key === 'rules' ? 'Rules' : 'Optimizer'}</h2>
                {(current.fallback || original.fallback) && (
                  <p role="status">
                    Optimizer used Rules fallback.{' '}
                    {current.fallback_reason ?? original.fallback_reason}
                  </p>
                )}
                {(!current.valid_for_comparison || !original.valid_for_comparison) && (
                  <p role="status">
                    A plan is infeasible. These metrics describe simulated output and do not
                    establish savings.
                  </p>
                )}
                <div className="analysis-table">
                  <table>
                    <thead>
                      <tr>
                        <th>Metric</th>
                        <th>Original</th>
                        <th>Modified</th>
                        <th>Change</th>
                      </tr>
                    </thead>
                    <tbody>
                      {metrics.map(([field, label, unit]) => (
                        <tr key={field}>
                          <th scope="row">{label}</th>
                          <td>
                            <Figure
                              value={original[field]}
                              unit={unit === 'money' ? currency : unit}
                            />
                          </td>
                          <td>
                            <Figure
                              value={current[field]}
                              unit={unit === 'money' ? currency : unit}
                            />
                          </td>
                          <td>
                            <Figure
                              value={delta[field]}
                              unit={unit === 'money' ? currency : unit === '%' ? 'pp' : unit}
                            />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            );
          })}
          <Assumptions data={result.data} />
        </div>
      )}
    </>
  );
}
export function WhatIf() {
  const { data, strategy } = useAnalysis();
  return (
    <AnalysisFrame title="What-If Lab">
      {data && (
        <Lab
          key={data.comparison.input_hash}
          data={data}
          initialStrategy={strategy === 'optimizer' ? 'optimizer' : 'rules'}
        />
      )}
    </AnalysisFrame>
  );
}
