import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { z } from 'zod';
import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { EmptyState } from '../../design/primitives/EmptyState';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { PlanningError, requestJSON } from '../../lib/planning-api';
import { useWizard } from './store';
import { useWizardResources } from './resources';
import { FieldErrorsContext } from './field-errors';
import { errorsFor } from './validation';
import { AppliancesStep } from './AppliancesStep';
import { ComfortStep } from './ComfortStep';
import { TariffStep } from './TariffStep';
import './wizard.css';
const weatherSchema = z.object({
  metadata: z.looseObject({ weather_source: z.string(), assumptions_version: z.string() }),
  weather: z.object({
    timestamps: z.array(z.string()),
    temperature_c: z.array(z.number()),
    irradiance_w_m2: z.array(z.number()),
    metadata: z.looseObject({ fallback_reason: z.string().nullable() }),
  }),
});
function NoDraft() {
  return (
    <Card>
      <EmptyState
        title="Start with your space."
        description="Choose an editable preset in Setup to start a shared browser draft."
        action={
          <Link className="button button-primary" to="/setup">
            Open setup wizard
          </Link>
        }
      />
    </Card>
  );
}
export function ZonesPage() {
  const state = useWizard();
  const resources = useWizardResources();
  return (
    <div className="wizard-page">
      <div className="page-heading">
        <h1 tabIndex={-1}>Zones and Appliances</h1>
        <p>
          Edit the same draft used by Setup. Changes clear previous results; Run again to compare.
        </p>
      </div>
      {!state.site ? (
        <NoDraft />
      ) : (
        <FieldErrorsContext.Provider value={errorsFor(state.site, state.run, state.rawFields)}>
          {resources.error ? (
            <Card role="alert">
              <p>{resources.error}</p>
              <Button onClick={resources.retry}>Retry catalog</Button>
            </Card>
          ) : resources.loading ? (
            <p role="status">Loading appliance catalog…</p>
          ) : (
            <AppliancesStep catalog={resources.catalog} />
          )}
          <ComfortStep />
          <Link to="/setup" className="button button-primary">
            Review and run in Setup
          </Link>
        </FieldErrorsContext.Provider>
      )}
    </div>
  );
}
export function TariffWeatherPage() {
  const state = useWizard();
  const [preview, setPreview] = useState<{
    revision: number;
    data: z.infer<typeof weatherSchema>;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);
  async function load() {
    if (!state.site) return;
    const controller = new AbortController();
    pending.current?.abort();
    pending.current = controller;
    setLoading(true);
    setError(null);
    try {
      const response = weatherSchema.safeParse(
        await requestJSON('/api/weather', {
          method: 'POST',
          signal: controller.signal,
          body: JSON.stringify({
            request: {
              location: state.site.location,
              start_date: state.run.date,
              days: 2,
              seed: state.run.seed,
            },
            offline: state.run.offline,
          }),
        }),
      );
      if (!response.success) throw new PlanningError('The weather response was incomplete.', 502);
      if (!controller.signal.aborted) setPreview({ revision: state.revision, data: response.data });
    } catch (reason) {
      if (!controller.signal.aborted)
        setError(reason instanceof Error ? reason.message : 'Weather could not be loaded.');
    } finally {
      if (pending.current === controller) setLoading(false);
    }
  }
  const data = preview?.revision === state.revision ? preview.data : null;
  return (
    <div className="wizard-page">
      <div className="page-heading">
        <h1 tabIndex={-1}>Tariff and Weather</h1>
        <p>Prices and forecast conditions for your shared Setup draft.</p>
      </div>
      {!state.site ? (
        <NoDraft />
      ) : (
        <FieldErrorsContext.Provider value={errorsFor(state.site, state.run, state.rawFields)}>
          <TariffStep />
          <Card className="wizard-section">
            <div className="section-header">
              <div>
                <h2>48-hour weather window</h2>
                <p>
                  {state.run.date} · {state.site.location.timezone} ·{' '}
                  {state.run.offline ? 'Seeded synthetic requested' : 'Open-Meteo requested'} · Seed{' '}
                  {state.run.seed}
                </p>
              </div>
              <Button
                loading={loading}
                onClick={() => {
                  void load();
                }}
              >
                Load weather preview
              </Button>
            </div>
            <p className="field-detail">
              All strategies use this forecast as actual weather (perfect foresight). Change date,
              seed or weather source in Setup’s review step.
            </p>
            {error && (
              <p role="alert" className="notice">
                {error}
              </p>
            )}
            {data && (
              <>
                <p className="notice">
                  Source: {data.metadata.weather_source}.{' '}
                  {data.weather.metadata.fallback_reason === 'offline_requested'
                    ? 'Offline weather requested.'
                    : data.weather.metadata.fallback_reason
                      ? `Provider fallback: ${data.weather.metadata.fallback_reason}`
                      : ''}{' '}
                  Assumptions {data.metadata.assumptions_version}.
                </p>
                <div className="weather-grid">
                  {Array.from({ length: 16 }, (_, i) => i * 12).map((i) => (
                    <div className="weather-hour" key={i}>
                      <h4>
                        {new Intl.DateTimeFormat('en', {
                          timeZone: state.site?.location.timezone.trim(),
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                          hour12: false,
                        }).format(new Date(data.weather.timestamps[i] ?? ''))}
                      </h4>
                      <p>
                        {data.weather.temperature_c[i]?.toFixed(1)} °C <SimulatedBadge />
                      </p>
                      <p>
                        {data.weather.irradiance_w_m2[i]?.toFixed(0)} W/m² <SimulatedBadge />
                      </p>
                    </div>
                  ))}
                </div>
                <p className="field-detail">
                  Three-hour samples of the 15-minute series. Weather and irradiance are simulated
                  inputs.
                </p>
              </>
            )}
          </Card>
          <Link to="/setup" className="button button-primary">
            Review and run in Setup
          </Link>
        </FieldErrorsContext.Provider>
      )}
    </div>
  );
}
