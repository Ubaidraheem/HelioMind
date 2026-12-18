import { useState } from 'react';
import { Minus, Plus, Trash2 } from 'lucide-react';
import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { Badge } from '../../design/primitives/Badge';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import {
  acKinds,
  essentialKinds,
  kinds,
  type CatalogEntry,
  type Group,
  type Run,
} from '../../lib/domain';
import { useWizard } from './store';
import {
  CheckField,
  ChoiceField,
  MinuteField,
  NumberField,
  SectionErrors,
  TextField,
  LazyDetails,
} from './fields';
import { installedPower } from './validation';

function requestSeed(group: Group): Run {
  return {
    id: `run-${crypto.randomUUID()}`,
    duration_minutes: 15,
    energy_per_run_kwh: (group.rated_watts / 1000) * group.count * 0.25,
    earliest_start_minute: 0,
    deadline_minute: 1440,
    power_profile_kw: null,
  };
}
function fromCatalog(entry: CatalogEntry, id: string, count: number, zone: string | null): Group {
  return {
    id,
    name: entry.name,
    kind: entry.kind,
    rated_watts: entry.rated_watts,
    flexibility: entry.flexibility,
    critical: entry.critical,
    follows_occupancy: entry.follows_occupancy,
    duty_profile: structuredClone(entry.duty_profile),
    ac: entry.ac ? { ...entry.ac } : null,
    runs:
      count > 0
        ? entry.runs.map((run) => ({
            ...structuredClone(run),
            energy_per_run_kwh: run.energy_per_run_kwh * count,
            power_profile_kw: run.power_profile_kw?.map((value) => value * count) ?? null,
          }))
        : [],
    zone_id: zone,
    count,
  };
}
export function AppliancesStep({ catalog }: { catalog: CatalogEntry[] }) {
  const state = useWizard();
  const site = state.site;
  const [addKind, setAddKind] = useState('');
  if (!site) return null;
  const powerInvalid =
    site.appliances.some(
      (group) =>
        group.count < 0 ||
        !Number.isInteger(group.count) ||
        group.rated_watts <= 0 ||
        !Number.isFinite((group.count * group.rated_watts) / 1000),
    ) || Object.keys(state.rawFields).some((path) => /^site\.appliances/.test(path));
  return (
    <>
      <div className="wizard-power">
        <div>
          <span className="eyebrow">CONNECTED EQUIPMENT</span>
          <h3>Installed electrical power estimate</h3>
          <p>Rated power × count. Duty cycles and cooling demand change actual simulated use.</p>
        </div>
        <div>
          <strong>
            {powerInvalid
              ? '—'
              : installedPower(site).toLocaleString(undefined, { maximumFractionDigits: 2 })}
            <small>kW</small>
          </strong>
          <SimulatedBadge />
        </div>
      </div>
      <Card className="wizard-section">
        <div className="section-header">
          <div>
            <h3>Your rooms</h3>
            <p className="field-detail">
              Rename rooms or add a zone with a copy of an existing zone's editable estimates.
            </p>
          </div>
          <Button
            variant="secondary"
            disabled={!site.zones[0]}
            onClick={() => {
              state.editSite((d) => {
                const source = site.zones[0];
                if (source)
                  d.zones.push({
                    ...structuredClone(source),
                    id: `zone-${crypto.randomUUID()}`,
                    name: 'New zone',
                  });
              });
            }}
          >
            <Plus size={15} aria-hidden="true" />
            Add zone
          </Button>
        </div>
        <div className="zone-list">
          {site.zones.map((zone, index) => (
            <div className="zone-row" key={index}>
              <TextField
                path={`site.zones.${String(index)}.name`}
                label={`Room ${String(index + 1)} name`}
                value={zone.name}
                onChange={(value) => {
                  state.editSite((d) => {
                    const item = d.zones[index];
                    if (item) item.name = value;
                  });
                }}
              />
              <details className="advanced-fields">
                <summary>Zone reference</summary>
                <TextField
                  path={`site.zones.${String(index)}.id`}
                  label={`${zone.name} reference`}
                  value={zone.id}
                  onChange={(value) => {
                    state.editSite((d) => {
                      const item = d.zones[index];
                      if (item) {
                        const before = item.id;
                        item.id = value;
                        for (const group of d.appliances)
                          if (group.zone_id === before) group.zone_id = value;
                      }
                    });
                  }}
                />
              </details>
              <Button
                variant="ghost"
                aria-label={`Remove ${zone.name}`}
                disabled={
                  site.zones.length === 1 ||
                  site.appliances.some((group) => group.zone_id === zone.id)
                }
                title="Move assigned appliances before removing a zone."
                onClick={() => {
                  state.removeItem('site.zones', index);
                }}
              >
                <Trash2 size={16} aria-hidden="true" />
              </Button>
            </div>
          ))}
        </div>
        <SectionErrors prefix="site.zones" />
      </Card>
      <div className="section-header editor-heading">
        <div>
          <h3>Appliances & circuits</h3>
          <p className="field-detail">
            All wattages and duty assumptions are editable estimates. Critical service is never
            shed.
          </p>
        </div>
      </div>
      <div className="appliance-list">
        {site.appliances.map((group, index) => {
          const p = `site.appliances.${String(index)}`;
          const template = catalog.find((entry) => entry.kind === group.kind);
          return (
            <Card className="appliance-card" key={index}>
              <div className="appliance-row">
                <div className="appliance-label">
                  <h4>{group.name}</h4>
                  <span>
                    {group.zone_id
                      ? site.zones.find((zone) => zone.id === group.zone_id)?.name
                      : 'Shared load'}{' '}
                    · {group.rated_watts.toLocaleString(undefined, { maximumFractionDigits: 2 })} W
                    each
                  </span>
                  <Badge>{group.critical ? 'Critical load' : group.flexibility}</Badge>
                </div>
                <div className="counter">
                  <Button
                    variant="ghost"
                    aria-label={`Decrease ${group.name}`}
                    disabled={group.count <= 0}
                    onClick={() => {
                      state.resizeGroup(index, Math.max(0, group.count - 1), template);
                    }}
                  >
                    <Minus size={15} aria-hidden="true" />
                  </Button>
                  <NumberField
                    path={`${p}.count`}
                    label={`${group.name} count`}
                    value={group.count}
                    min={0}
                    step={1}
                    onNumber={(value) => {
                      state.resizeGroup(index, value, template);
                    }}
                  />
                  <Button
                    variant="ghost"
                    aria-label={`Increase ${group.name}`}
                    onClick={() => {
                      state.resizeGroup(index, group.count + 1, template);
                    }}
                  >
                    <Plus size={15} aria-hidden="true" />
                  </Button>
                </div>
              </div>
              <LazyDetails title="Edit power, schedules & details">
                <div className="form-grid">
                  <TextField
                    path={`${p}.name`}
                    label="Appliance name"
                    value={group.name}
                    onChange={(value) => {
                      state.editSite((d) => {
                        const g = d.appliances[index];
                        if (g) g.name = value;
                      });
                    }}
                  />
                  <TextField
                    path={`${p}.id`}
                    label="Appliance reference"
                    value={group.id}
                    onChange={(value) => {
                      state.editSite((d) => {
                        const g = d.appliances[index];
                        if (g) g.id = value;
                      });
                    }}
                  />
                  <ChoiceField
                    path={`${p}.kind`}
                    label="Appliance type"
                    value={group.kind}
                    hint="Changing type loads its editable catalog configuration."
                    onChange={(value) => {
                      const entry = catalog.find((item) => item.kind === value);
                      if (entry)
                        state.editSite((d) => {
                          d.appliances[index] = fromCatalog(
                            entry,
                            group.id,
                            group.count,
                            entry.follows_occupancy || acKinds.includes(entry.kind)
                              ? (group.zone_id ?? site.zones[0]?.id ?? null)
                              : group.zone_id,
                          );
                        });
                    }}
                  >
                    {kinds.map((kind) => (
                      <option key={kind} value={kind}>
                        {kind.replaceAll('_', ' ')}
                      </option>
                    ))}
                  </ChoiceField>
                  <ChoiceField
                    path={`${p}.zone_id`}
                    label="Assigned zone"
                    value={group.zone_id ?? ''}
                    onChange={(value) => {
                      state.editSite((d) => {
                        const g = d.appliances[index];
                        if (g) g.zone_id = value || null;
                      });
                    }}
                  >
                    <option value="">Shared / no zone</option>
                    {site.zones.map((zone) => (
                      <option key={zone.id} value={zone.id}>
                        {zone.name}
                      </option>
                    ))}
                  </ChoiceField>
                  <NumberField
                    path={`${p}.rated_watts`}
                    label="Rated electrical watts per unit"
                    value={group.rated_watts}
                    min={0}
                    step="any"
                    hint={
                      group.ac
                        ? 'Changing watts also updates cooling capacity at the current COP.'
                        : 'Editable equipment estimate.'
                    }
                  />
                  <ChoiceField
                    path={`${p}.flexibility`}
                    label="Flexibility class"
                    value={group.flexibility}
                    onChange={(value) => {
                      state.editSite((d) => {
                        const g = d.appliances[index];
                        if (!g) return;
                        g.flexibility = value as Group['flexibility'];
                        g.critical = value === 'critical';
                        if (value === 'shiftable') {
                          g.follows_occupancy = false;
                          g.duty_profile = { weekday: [], weekend: [], idle_fraction: 0 };
                          if (g.count > 0 && !g.runs.length) g.runs = [requestSeed(group)];
                        } else g.runs = [];
                      });
                    }}
                  >
                    {['critical', 'shiftable', 'thermal', 'normal'].map((value) => (
                      <option key={value} value={value}>
                        {value}
                      </option>
                    ))}
                  </ChoiceField>
                </div>
                <div className="check-grid">
                  <CheckField
                    path={`${p}.critical`}
                    label="Critical service"
                    checked={group.critical}
                    disabled={essentialKinds.includes(group.kind) || acKinds.includes(group.kind)}
                    onChange={(value) => {
                      state.editSite((d) => {
                        const g = d.appliances[index];
                        if (g) {
                          g.critical = value;
                          g.flexibility = value
                            ? 'critical'
                            : g.kind === 'ceiling_fan'
                              ? 'thermal'
                              : 'normal';
                          g.runs = [];
                        }
                      });
                    }}
                  />
                  <CheckField
                    path={`${p}.follows_occupancy`}
                    label="Demand follows zone occupancy"
                    checked={group.follows_occupancy}
                    disabled={group.flexibility === 'shiftable'}
                    onChange={(value) => {
                      state.editSite((d) => {
                        const g = d.appliances[index];
                        if (g) g.follows_occupancy = value;
                      });
                    }}
                  />
                </div>
                {group.ac && (
                  <div className="form-grid">
                    <NumberField
                      path={`${p}.ac.cooling_capacity_kw`}
                      label="Cooling capacity per unit (kW thermal)"
                      value={group.ac.cooling_capacity_kw}
                      min={0}
                      step="any"
                    />
                    <NumberField
                      path={`${p}.ac.cop`}
                      label="Coefficient of performance (COP)"
                      value={group.ac.cop}
                      min={0}
                      step="any"
                    />
                    <NumberField
                      path={`${p}.ac.minimum_modulation_fraction`}
                      label="Minimum modulation fraction"
                      value={group.ac.minimum_modulation_fraction}
                      min={0}
                      max={1}
                      step="any"
                    />
                    <CheckField
                      path={`${p}.ac.inverter`}
                      label="Inverter AC"
                      checked={group.ac.inverter}
                      hint="Must agree with the selected appliance type."
                      onChange={(value) => {
                        state.editSite((d) => {
                          const g = d.appliances[index];
                          if (g?.ac) g.ac.inverter = value;
                        });
                      }}
                    />
                  </div>
                )}
                {group.flexibility !== 'shiftable' ? (
                  <>
                    <NumberField
                      path={`${p}.duty_profile.idle_fraction`}
                      label="Duty fraction outside profile windows"
                      value={group.duty_profile.idle_fraction}
                      min={0}
                      max={1}
                      step="any"
                    />
                    {(['weekday', 'weekend'] as const).map((day) => (
                      <div className="profile-editor" key={day}>
                        <div className="section-header">
                          <h4>{day} duty profile</h4>
                          <Button
                            variant="ghost"
                            onClick={() => {
                              state.editSite((d) => {
                                d.appliances[index]?.duty_profile[day].push({
                                  window: { start_minute: 0, end_minute: 1440 },
                                  fraction: 1,
                                });
                              });
                            }}
                          >
                            <Plus size={14} aria-hidden="true" />
                            Add duty window
                          </Button>
                        </div>
                        {group.duty_profile[day].map((period, j) => {
                          const path = `${p}.duty_profile.${day}.${String(j)}`;
                          return (
                            <div className="profile-row" key={j}>
                              <MinuteField
                                path={`${path}.window.start_minute`}
                                label="Duty start"
                                value={period.window.start_minute}
                                onChange={(value) => {
                                  state.editSite((d) => {
                                    const item = d.appliances[index]?.duty_profile[day][j];
                                    if (item) item.window.start_minute = value;
                                  });
                                }}
                              />
                              <MinuteField
                                path={`${path}.window.end_minute`}
                                label="Duty end"
                                value={period.window.end_minute}
                                end
                                onChange={(value) => {
                                  state.editSite((d) => {
                                    const item = d.appliances[index]?.duty_profile[day][j];
                                    if (item) item.window.end_minute = value;
                                  });
                                }}
                              />
                              <NumberField
                                path={`${path}.fraction`}
                                label="Duty fraction"
                                value={period.fraction}
                                min={0}
                                max={1}
                                step="any"
                              />
                              <Button
                                variant="ghost"
                                aria-label={`Remove ${day} duty window ${String(j + 1)}`}
                                onClick={() => {
                                  state.removeItem(`${p}.duty_profile.${day}`, j);
                                }}
                              >
                                <Trash2 size={14} aria-hidden="true" />
                              </Button>
                            </div>
                          );
                        })}
                      </div>
                    ))}
                  </>
                ) : (
                  <div className="run-editor">
                    <p className="field-detail">
                      Energy and power profiles describe the whole group. Changing count scales its
                      run requests. Runs are uninterrupted and scheduled identically for every
                      strategy.
                    </p>
                    {group.runs.map((run, j) => {
                      const r = `${p}.runs.${String(j)}`;
                      return (
                        <fieldset className="run-fields" key={j}>
                          <legend>Run {j + 1}</legend>
                          <div className="form-grid">
                            <TextField
                              path={`${r}.id`}
                              label="Run reference"
                              value={run.id}
                              onChange={(value) => {
                                state.editSite((d) => {
                                  const item = d.appliances[index]?.runs[j];
                                  if (item) item.id = value;
                                });
                              }}
                            />
                            <NumberField
                              path={`${r}.energy_per_run_kwh`}
                              label="Group energy per run (kWh)"
                              value={run.energy_per_run_kwh}
                              min={0}
                              step="any"
                            />
                            <NumberField
                              path={`${r}.duration_minutes`}
                              label="Duration (minutes)"
                              value={run.duration_minutes}
                              min={15}
                              max={1440}
                              step={15}
                            />
                            <MinuteField
                              path={`${r}.earliest_start_minute`}
                              label="Earliest start"
                              value={run.earliest_start_minute}
                              onChange={(value) => {
                                state.editSite((d) => {
                                  const item = d.appliances[index]?.runs[j];
                                  if (item) item.earliest_start_minute = value;
                                });
                              }}
                            />
                            <MinuteField
                              path={`${r}.deadline_minute`}
                              label="Deadline"
                              value={run.deadline_minute}
                              end
                              onChange={(value) => {
                                state.editSite((d) => {
                                  const item = d.appliances[index]?.runs[j];
                                  if (item) item.deadline_minute = value;
                                });
                              }}
                            />
                          </div>
                          <CheckField
                            path={`${r}.power_profile_kw`}
                            label="Use an explicit 15-minute group power profile"
                            checked={run.power_profile_kw !== null}
                            onChange={(value) => {
                              state.editSite((d) => {
                                const item = d.appliances[index]?.runs[j];
                                if (item)
                                  item.power_profile_kw = value
                                    ? Array.from(
                                        {
                                          length: Math.max(
                                            1,
                                            Math.min(96, Math.floor(item.duration_minutes / 15)),
                                          ),
                                        },
                                        () =>
                                          item.energy_per_run_kwh / (item.duration_minutes / 60),
                                      )
                                    : null;
                              });
                            }}
                          />
                          {run.power_profile_kw && (
                            <div className="profile-values">
                              {run.power_profile_kw.map((power, k) => (
                                <NumberField
                                  key={k}
                                  path={`${r}.power_profile_kw.${String(k)}`}
                                  label={`Interval ${String(k + 1)} power (kW)`}
                                  value={power}
                                  min={0}
                                  step="any"
                                />
                              ))}
                            </div>
                          )}
                          <Button
                            variant="ghost"
                            onClick={() => {
                              state.removeItem(`${p}.runs`, j);
                            }}
                          >
                            <Trash2 size={14} aria-hidden="true" />
                            Remove run
                          </Button>
                        </fieldset>
                      );
                    })}
                    <Button
                      variant="secondary"
                      disabled={group.count <= 0}
                      onClick={() => {
                        state.editSite((d) => {
                          d.appliances[index]?.runs.push(requestSeed(group));
                        });
                      }}
                    >
                      <Plus size={14} aria-hidden="true" />
                      Add run
                    </Button>
                    <p className="field-detail">
                      A new request starts as 15 minutes at this group's rated power. Edit its
                      energy, duration and window.
                    </p>
                  </div>
                )}
                <Button
                  variant="ghost"
                  onClick={() => {
                    state.removeItem('site.appliances', index);
                  }}
                >
                  <Trash2 size={14} aria-hidden="true" />
                  Remove appliance group
                </Button>
              </LazyDetails>
              <SectionErrors prefix={p} />
            </Card>
          );
        })}
      </div>
      <Card className="wizard-section">
        <div className="add-appliance">
          <ChoiceField
            path="new-appliance"
            label="Add an appliance from the catalog"
            value={addKind}
            onChange={setAddKind}
          >
            <option value="">Choose equipment</option>
            {catalog.map((entry) => (
              <option key={entry.kind} value={entry.kind}>
                {entry.name}
              </option>
            ))}
          </ChoiceField>
          <Button
            variant="secondary"
            disabled={!addKind}
            onClick={() => {
              const entry = catalog.find((item) => item.kind === addKind);
              if (entry)
                state.editSite((d) => {
                  d.appliances.push(
                    fromCatalog(
                      entry,
                      `load-${crypto.randomUUID()}`,
                      1,
                      entry.follows_occupancy || acKinds.includes(entry.kind)
                        ? (site.zones[0]?.id ?? null)
                        : null,
                    ),
                  );
                });
            }}
          >
            <Plus size={15} aria-hidden="true" />
            Add appliance
          </Button>
        </div>
        {catalog.find((entry) => entry.kind === addKind)?.justification && (
          <p className="field-detail">
            {catalog.find((entry) => entry.kind === addKind)?.justification}
          </p>
        )}
      </Card>
    </>
  );
}
