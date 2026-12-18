import { Card } from '../../design/primitives/Card';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { number, timeLabel, type Interval, type Site } from './plan-data';

export function DecisionExplainer({
  row,
  site,
  label,
}: {
  row: Interval | undefined;
  site: Site;
  label: string;
}) {
  const reading = (value: number | null, unit: string) =>
    value === null ? 'Not scheduled' : number.format(value) + ' ' + unit;
  return (
    <Card
      role="region"
      className="analysis-card decision-panel"
      aria-label={label + ' decision explainer'}
    >
      <h3>{label}</h3>
      {!row ? (
        <p>Interval data is missing for this strategy.</p>
      ) : (
        <>
          <p>
            {timeLabel(row.starts_at, site.location.timezone)}–
            {timeLabel(row.ends_at, site.location.timezone)} · {row.tariff_period} ·{' '}
            {row.grid_available ? 'Grid available' : 'Grid outage'}
          </p>
          <p>
            <strong>Action</strong>{' '}
            {row.action_codes?.length
              ? row.action_codes.map((value) => value.replaceAll('_', ' ').toLowerCase()).join(', ')
              : 'No action details supplied'}
          </p>
          <p>
            <strong>Reason</strong> <code>{row.reason_code ?? 'Unavailable'}</code>
          </p>
          <p>
            {row.explanation ?? 'A plain-language explanation was not supplied for this interval.'}
          </p>
          <dl className="analysis-numbers">
            {[
              ['Solar generation', row.solar_potential_kw],
              ['Requested load', row.requested_load_kw],
              ['Served load', row.served_load_kw],
              ['Battery charging', row.solar_to_battery_kw + row.grid_to_battery_kw],
              ['Battery discharge', row.battery_discharge_kw],
              ['Grid import', row.grid_to_load_kw + row.grid_to_battery_kw],
            ].map(([name, value]) => (
              <div key={name}>
                <dt>{name}</dt>
                <dd>
                  {reading(Number(value), 'kW')} <SimulatedBadge />
                </dd>
              </div>
            ))}
          </dl>
          <div className="analysis-zone-readings">
            {row.zones.length ? (
              row.zones.map((zone) => (
                <div key={zone.zone_id}>
                  <h4>
                    {site.zones.find((item) => item.id === zone.zone_id)?.name ?? zone.zone_id}
                  </h4>
                  <p>
                    Setpoint {reading(zone.setpoint_c, '°C')} <SimulatedBadge />
                  </p>
                  <p>
                    Indoor {reading(zone.indoor_temperature_c, '°C')} <SimulatedBadge />
                  </p>
                  <p>{zone.explanation ?? 'Zone decision details are unavailable.'}</p>
                </div>
              ))
            ) : (
              <p>Zone readings are missing for this interval.</p>
            )}
          </div>
        </>
      )}
    </Card>
  );
}
