import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { modes } from '../../lib/domain';
import { useWizard } from './store';
import {
  CheckField,
  ChoiceField,
  NumberField,
  SectionErrors,
  TextField,
  WindowEditor,
} from './fields';
import { installedPower } from './validation';

export function ReviewStep() {
  const state = useWizard();
  const site = state.site;
  if (!site) return null;
  return (
    <>
      <Card className="review-banner">
        <span className="eyebrow">READY TO SEE THE DIFFERENCE?</span>
        <h3>One site. Four fair comparisons.</h3>
        <p>
          Baseline, the labelled six-hour pre-start reference, Rules and Optimizer use the same
          weather, appliance schedule and physical models. Appliance start times are scheduled by
          rules, not optimized by the LP.
        </p>
      </Card>
      <div className="review-grid">
        {[
          {
            title: site.name,
            detail: `${site.location.city} · ${site.location.timezone}`,
            step: 0,
          },
          {
            title: `${String(site.zones.length)} zones`,
            detail: `${String(site.appliances.reduce((n, g) => n + g.count, 0))} appliances · ${installedPower(site).toFixed(2)} kW installed rating`,
            step: 1,
          },
          {
            title: `${String(site.solar.capacity_kw)} kW solar`,
            detail: `${String(site.battery.capacity_kwh)} kWh battery · ${String(site.battery.initial_soc_percent)}% initial SOC`,
            step: 2,
          },
          {
            title: site.tariff.name,
            detail: `${site.tariff.currency} · separate weekday and weekend prices`,
            step: 3,
          },
          {
            title: 'Comfort & occupancy',
            detail: site.zones
              .map(
                (z) =>
                  `${z.name}: ${String(z.comfort.minimum_c)}–${String(z.comfort.maximum_c)} °C`,
              )
              .join(' / '),
            step: 4,
          },
        ].map((item) => (
          <Card key={item.step} className="review-tile">
            <h4>{item.title}</h4>
            <p>{item.detail}</p>
            <Button
              variant="ghost"
              onClick={() => {
                state.goTo(item.step);
              }}
            >
              Edit {['site', 'rooms & loads', 'energy assets', 'tariff', 'comfort'][item.step]}
            </Button>
          </Card>
        ))}
      </div>
      <Card className="wizard-section">
        <h3>Simulation settings</h3>
        <div className="form-grid">
          <TextField
            path="run.name"
            label="Plan name"
            value={state.run.name}
            onChange={(value) => {
              state.editRun((d) => {
                d.name = value;
              });
            }}
          />
          <TextField
            path="run.date"
            label="Plan date"
            type="date"
            value={state.run.date}
            onChange={(value) => {
              state.editRun((d) => {
                d.date = value;
              });
            }}
          />
          <ChoiceField
            path="run.mode"
            label="Decision mode"
            value={state.run.mode}
            onChange={(value) => {
              state.editRun((d) => {
                d.mode = value as typeof d.mode;
              });
            }}
          >
            {modes.map((mode) => (
              <option key={mode} value={mode}>
                {mode.replaceAll('_', ' ').replace(/^./, (c) => c.toUpperCase())}
              </option>
            ))}
          </ChoiceField>
          <NumberField
            path="run.seed"
            label="Weather seed"
            value={state.run.seed}
            min={0}
            step={1}
          />
        </div>
        <CheckField
          path="run.offline"
          label="Use seeded synthetic weather (fully offline)"
          checked={state.run.offline}
          onChange={(value) => {
            state.editRun((d) => {
              d.offline = value;
            });
          }}
          hint="Uncheck to request Open-Meteo; provider failure is visibly labelled as synthetic fallback."
        />
        <p className="field-detail">
          A 24-hour plan uses a 48-hour weather window. All figures are simulated, with
          perfect-foresight weather.
        </p>
        <details className="advanced-fields">
          <summary>Grid outage windows</summary>
          <WindowEditor
            path="run.grid_outages"
            title="Grid outage"
            values={state.run.grid_outages}
            onChange={(index, key, value) => {
              state.editRun((d) => {
                const window = d.grid_outages[index];
                if (window) window[key] = value;
              });
            }}
            onAdd={() => {
              state.editRun((d) => {
                d.grid_outages.push({ start_minute: 1140, end_minute: 1200 });
              });
            }}
            onRemove={(index) => {
              state.removeItem('run.grid_outages', index);
            }}
          />
        </details>
        <SectionErrors prefix="run" />
      </Card>
    </>
  );
}
