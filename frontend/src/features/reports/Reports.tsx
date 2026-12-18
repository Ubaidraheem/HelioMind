import { useState, type FormEvent } from 'react';
import { Button } from '../../design/primitives/Button';
import { Select } from '../../design/primitives/Select';
import { Card } from '../../design/primitives/Card';
import { useScenarios } from '../../app/scenario-context';
import {
  requestJSON,
  strategyKeys,
  strategyLabels,
  strategySummarySchema,
} from '../../lib/planning-api';
import { AnalysisFrame } from '../analysis/AnalysisFrame';
import { useAnalysis } from '../analysis/analysis-context';
import { Figure, RequestState } from '../explore/ExploreUI';
import { originalRequest, useExploreRequest } from '../explore/explore-api';
import { z } from 'zod';

const snapshotSchema = z.object({
  name: z.string(),
  metadata: z.object({ date: z.string().nullable(), weather_source: z.string().nullable() }),
  results: z.object({
    baseline: strategySummarySchema,
    comfort_matched_reference: strategySummarySchema,
    rules: strategySummarySchema,
    optimizer: strategySummarySchema,
  }),
});
const idSchema = z.object({ id: z.string() });
const metrics = [
  ['gross_bill', 'Gross bill'],
  ['inventory_credit', 'Inventory credit'],
  ['adjusted_cost', 'Adjusted cost'],
  ['comfort_percentage', 'Occupied comfort'],
  ['unmet_degree_hours', 'Unmet comfort'],
  ['peak_hour_grid_kwh', 'Peak grid energy'],
] as const;

export default function Reports() {
  const { data, strategy } = useAnalysis();
  const { scenarios, retry: refresh, loading: listing, error: listError } = useScenarios();
  const [left, setLeft] = useState('');
  const [right, setRight] = useState('');
  const [status, setStatus] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const a = useExploreRequest(
    '/api/scenarios/' + encodeURIComponent(left),
    snapshotSchema,
    left ? 'GET' : null,
  );
  const b = useExploreRequest(
    '/api/scenarios/' + encodeURIComponent(right),
    snapshotSchema,
    right ? 'GET' : null,
  );
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!data || busy) return;
    const field = new FormData(event.currentTarget).get('name');
    const name = typeof field === 'string' ? field.trim() : '';
    if (!name) {
      setError('Enter a scenario name.');
      return;
    }
    setBusy(true);
    setError(null);
    setStatus('');
    try {
      const saved = idSchema.parse(
        await requestJSON(
          '/api/scenarios',
          { method: 'POST', body: JSON.stringify({ name, request: originalRequest(data) }) },
          120000,
        ),
      );
      if (left && left !== saved.id) setRight(saved.id);
      else setLeft(saved.id);
      refresh();
      setStatus('Scenario saved.');
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Saving failed.');
    } finally {
      setBusy(false);
    }
  }
  async function download(format: 'csv' | 'pdf', id?: string) {
    if (busy || (!id && !data)) return;
    setBusy(true);
    setError(null);
    setStatus('');
    try {
      const payload = id
        ? { saved_scenario_id: id }
        : data
          ? { request: originalRequest(data) }
          : null;
      const response = await fetch('/api/export/' + format, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error('Export failed (HTTP ' + String(response.status) + ').');
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = 'heliomind-plan.' + format;
      link.click();
      window.setTimeout(() => {
        URL.revokeObjectURL(url);
      }, 1000);
      setStatus(format.toUpperCase() + ' downloaded.');
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Export failed.');
    } finally {
      setBusy(false);
    }
  }
  return (
    <AnalysisFrame title="Reports and Scenarios" showWithoutPlan>
      <Card className="analysis-card">
        <h2>Save or export the active comparison</h2>
        <p>Save the resolved site, weather and all four strategy results as a snapshot.</p>
        <form
          className="advisor-form"
          onSubmit={(event) => {
            void save(event);
          }}
        >
          <label>
            Scenario name
            <input
              name="name"
              defaultValue={data?.inputs.scenario.name ?? ''}
              maxLength={120}
              required
            />
          </label>
          <Button type="submit" disabled={busy || !data}>
            Save scenario
          </Button>
        </form>
        <div className="analysis-toolbar">
          <Button
            variant="secondary"
            disabled={busy || !data}
            onClick={() => {
              void download('csv');
            }}
          >
            Export current CSV
          </Button>
          <Button
            variant="secondary"
            disabled={busy || !data}
            onClick={() => {
              void download('pdf');
            }}
          >
            Export current PDF
          </Button>
        </div>
        {busy && <p role="status">Preparing your report…</p>}
        {status && <p role="status">{status}</p>}
        {error && <p role="alert">{error}</p>}
      </Card>
      <Card className="analysis-card">
        <h2>Compare saved scenarios</h2>
        {listing ? (
          <p role="status">Loading saved scenarios…</p>
        ) : listError ? (
          <p role="alert">{listError}</p>
        ) : scenarios.length < 2 ? (
          <p>Save two scenarios to compare them side by side.</p>
        ) : null}
        <div className="explore-pair">
          {(
            [
              ['First saved scenario', left, setLeft, right],
              ['Second saved scenario', right, setRight, left],
            ] as const
          ).map(([label, value, change, exclude]) => (
            <Select
              key={label}
              label={label}
              value={value}
              onChange={(event) => {
                change(event.currentTarget.value);
              }}
            >
              <option value="">Choose a scenario</option>
              {scenarios
                .filter((item) => item.id !== exclude)
                .map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
            </Select>
          ))}
        </div>
        <RequestState {...a} />
        <RequestState {...b} />
        <div className="explore-pair">
          {(
            [
              ['First', a, left],
              ['Second', b, right],
            ] as const
          ).map(([label, response, id]) => {
            if (!id || !response.data || response.stale) return null;
            const saved = response.data;
            return (
              <Card key={label} className="analysis-card">
                <h3>{saved.name}</h3>
                <p>
                  {saved.metadata.date} · {saved.metadata.weather_source}
                </p>
                <div className="analysis-table">
                  <table>
                    <thead>
                      <tr>
                        <th>Strategy</th>
                        <th>Gross bill</th>
                        <th>Comfort</th>
                      </tr>
                    </thead>
                    <tbody>
                      {strategyKeys.map((key) => (
                        <tr key={key}>
                          <th scope="row">{strategyLabels[key]}</th>
                          <td>
                            <Figure
                              value={saved.results[key].gross_bill}
                              unit={saved.results[key].currency}
                            />
                          </td>
                          <td>
                            <Figure value={saved.results[key].comfort_percentage} unit="%" />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <details>
                  <summary>Metrics for {strategyLabels[strategy]}</summary>
                  <dl className="advisor-metrics">
                    {metrics.map(([key, title]) => (
                      <div key={key}>
                        <dt>{title}</dt>
                        <dd>
                          <Figure
                            value={saved.results[strategy][key]}
                            unit={
                              key === 'comfort_percentage'
                                ? '%'
                                : key === 'unmet_degree_hours'
                                  ? '°C·h'
                                  : key === 'peak_hour_grid_kwh'
                                    ? 'kWh'
                                    : saved.results[strategy].currency
                            }
                          />
                        </dd>
                      </div>
                    ))}
                  </dl>
                </details>
                {saved.results.optimizer.fallback && (
                  <p role="status">Optimizer used the Rules fallback.</p>
                )}
                <div className="analysis-toolbar">
                  <Button
                    variant="secondary"
                    disabled={busy}
                    onClick={() => {
                      void download('csv', id);
                    }}
                  >
                    Export saved CSV
                  </Button>
                  <Button
                    variant="secondary"
                    disabled={busy}
                    onClick={() => {
                      void download('pdf', id);
                    }}
                  >
                    Export saved PDF
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      </Card>
    </AnalysisFrame>
  );
}
