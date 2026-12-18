import { Card } from '../../design/primitives/Card';
import { useWizard } from './store';
import { NumberField, SectionErrors, WindowEditor } from './fields';

export function ComfortStep() {
  const state = useWizard();
  const site = state.site;
  if (!site) return null;
  return (
    <>
      <p className="wizard-intro">
        Set a comfortable band for occupied intervals. Indoor temperature starts at your preferred
        setpoint; unmet comfort stays visible.
      </p>
      <div className="comfort-list">
        {site.zones.map((zone, index) => {
          const p = `site.zones.${String(index)}`;
          return (
            <Card className="wizard-section comfort-zone" key={zone.id}>
              <div className="section-header">
                <div>
                  <span className="eyebrow">ZONE {index + 1}</span>
                  <h3>{zone.name}</h3>
                </div>
                <span className="estimate-label">Editable estimates</span>
              </div>
              <div className="comfort-band-fields">
                <NumberField
                  path={`${p}.comfort.minimum_c`}
                  label={`${zone.name} minimum (°C)`}
                  value={zone.comfort.minimum_c}
                  step="any"
                />
                <NumberField
                  path={`${p}.comfort.preferred_c`}
                  label={`${zone.name} preferred (°C)`}
                  value={zone.comfort.preferred_c}
                  step="any"
                />
                <NumberField
                  path={`${p}.comfort.maximum_c`}
                  label={`${zone.name} maximum (°C)`}
                  value={zone.comfort.maximum_c}
                  step="any"
                />
              </div>
              <SectionErrors prefix={`${p}.comfort`} />
              <div className="occupancy-grid">
                {(['weekday', 'weekend'] as const).map((day) => (
                  <WindowEditor
                    key={day}
                    path={`${p}.occupancy.${day}`}
                    title={`${zone.name} ${day}`}
                    values={zone.occupancy[day]}
                    onChange={(i, key, value) => {
                      state.editSite((d) => {
                        const item = d.zones[index]?.occupancy[day][i];
                        if (item) item[key] = value;
                      });
                    }}
                    onAdd={() => {
                      state.editSite((d) => {
                        d.zones[index]?.occupancy[day].push({ start_minute: 0, end_minute: 1440 });
                      });
                    }}
                    onRemove={(i) => {
                      state.removeItem(`${p}.occupancy.${day}`, i);
                    }}
                  />
                ))}
              </div>
              <details className="advanced-fields">
                <summary>Thermal response and gain estimates</summary>
                <p className="field-detail">
                  Copied from the selected preset. These are editable one-node room estimates, not a
                  building survey.
                </p>
                <div className="form-grid">
                  <NumberField
                    path={`${p}.thermal.resistance_c_per_kw`}
                    label="Thermal resistance (°C/kW)"
                    value={zone.thermal.resistance_c_per_kw}
                    min={0}
                    step="any"
                  />
                  <NumberField
                    path={`${p}.thermal.capacitance_kwh_per_c`}
                    label="Thermal capacitance (kWh/°C)"
                    value={zone.thermal.capacitance_kwh_per_c}
                    min={0}
                    step="any"
                  />
                  <NumberField
                    path={`${p}.thermal.background_gain_kw`}
                    label="Background heat gain (kW)"
                    value={zone.thermal.background_gain_kw}
                    min={0}
                    step="any"
                  />
                  <NumberField
                    path={`${p}.thermal.occupied_gain_kw`}
                    label="Occupied heat gain (kW)"
                    value={zone.thermal.occupied_gain_kw}
                    min={0}
                    step="any"
                  />
                  <NumberField
                    path={`${p}.thermal.effective_solar_area_m2`}
                    label="Effective solar gain area (m²)"
                    value={zone.thermal.effective_solar_area_m2}
                    min={0}
                    step="any"
                  />
                </div>
                <SectionErrors prefix={`${p}.thermal`} />
              </details>
            </Card>
          );
        })}
      </div>
    </>
  );
}
