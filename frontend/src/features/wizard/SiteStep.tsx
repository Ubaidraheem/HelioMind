import { Building2, GraduationCap, HeartPulse, Home, Landmark, Store, Check } from 'lucide-react';
import { Card } from '../../design/primitives/Card';
import type { Site } from '../../lib/domain';
import { useWizard } from './store';
import { TextField, NumberField } from './fields';

const icons = {
  household: Home,
  apartment: Building2,
  school: GraduationCap,
  clinic: HeartPulse,
  small_office: Store,
  community_hall: Landmark,
};
export function SiteStep({ presets }: { presets: Site[] }) {
  const state = useWizard();
  const site = state.site;
  return (
    <>
      <p className="wizard-intro">
        Choose a starting point. Every equipment size, room and schedule remains editable.
      </p>
      <div className="preset-grid">
        {presets.map((preset) => {
          const Icon = icons[preset.site_type];
          const selected = state.presetId === preset.id;
          return (
            <button
              type="button"
              className={`preset-card ${selected ? 'preset-selected' : ''}`}
              key={preset.id}
              aria-pressed={selected}
              onClick={() => {
                state.selectPreset(preset);
              }}
            >
              <span className="preset-icon">
                <Icon size={22} aria-hidden="true" />
              </span>
              <strong>{preset.name}</strong>
              <span>
                {preset.location.city} · {preset.zones.length}{' '}
                {preset.zones.length === 1 ? 'zone' : 'zones'}
              </span>
              <span className="preset-label">
                Editable estimates {selected && <Check size={14} aria-hidden="true" />}
              </span>
            </button>
          );
        })}
      </div>
      {site && (
        <Card className="wizard-section">
          <div className="section-header">
            <h3>Make it your site</h3>
            <span className="field-detail">Draft saved on this browser</span>
          </div>
          <div className="form-grid">
            <TextField
              path="site.name"
              label="Site name"
              value={site.name}
              onChange={(value) => {
                state.editSite((d) => {
                  d.name = value;
                });
              }}
            />
            <TextField
              path="site.id"
              label="Site reference"
              value={site.id}
              hint="Unique reference used when saving this site."
              onChange={(value) => {
                state.editSite((d) => {
                  d.id = value;
                });
              }}
            />
            <TextField
              path="site.location.city"
              label="City"
              value={site.location.city}
              onChange={(value) => {
                state.editSite((d) => {
                  d.location.city = value;
                });
              }}
            />
            <TextField
              path="site.location.timezone"
              label="Timezone"
              value={site.location.timezone}
              onChange={(value) => {
                state.editSite((d) => {
                  d.location.timezone = value;
                });
              }}
            />
          </div>
          <details className="advanced-fields">
            <summary>Location coordinates</summary>
            <div className="form-grid">
              <NumberField
                path="site.location.latitude"
                label="Latitude"
                value={site.location.latitude}
                min={-90}
                max={90}
                step="any"
              />
              <NumberField
                path="site.location.longitude"
                label="Longitude"
                value={site.location.longitude}
                min={-180}
                max={180}
                step="any"
              />
            </div>
          </details>
        </Card>
      )}
    </>
  );
}
