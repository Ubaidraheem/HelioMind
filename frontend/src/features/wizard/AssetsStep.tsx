import { motion, useReducedMotion } from 'framer-motion';
import { BatteryCharging, Sun, Zap } from 'lucide-react';
import { Card } from '../../design/primitives/Card';
import { useWizard } from './store';
import { CheckField, NumberField, SectionErrors } from './fields';

export function AssetsStep() {
  const state = useWizard();
  const site = state.site;
  const reduced = useReducedMotion();
  if (!site) return null;
  return (
    <>
      <Card className="energy-flow">
        <div className="energy-flow-copy">
          <span className="eyebrow">AN ENERGY MIX THAT FITS</span>
          <h3>Bring your assets into balance.</h3>
          <p>
            Configure the equipment you have. This diagram shows connections, not live power
            dispatch.
          </p>
        </div>
        <div className="energy-flow-picture" aria-hidden="true">
          <svg viewBox="0 0 400 90" className="energy-flow-lines">
            <motion.path
              d="M65 45H335"
              className="flow-path"
              animate={reduced ? {} : { strokeDashoffset: [0, -24] }}
              transition={{ repeat: Infinity, duration: 1.5, ease: 'linear' }}
            />
          </svg>
          <span className={`flow-node ${site.solar.capacity_kw > 0 ? 'flow-present' : ''}`}>
            <Sun size={24} />
            <span>Solar</span>
          </span>
          <span className={`flow-node ${site.battery.capacity_kwh > 0 ? 'flow-present' : ''}`}>
            <BatteryCharging size={24} />
            <span>Storage</span>
          </span>
          <span className="flow-node flow-present">
            <Zap size={24} />
            <span>Grid & loads</span>
          </span>
        </div>
      </Card>
      <div className="asset-grid">
        <Card className="wizard-section">
          <h3>Solar array</h3>
          <p className="field-detail">
            An editable equipment estimate. Set capacity to zero for a site without solar.
          </p>
          <NumberField
            path="site.solar.capacity_kw"
            label="Solar capacity (kW)"
            value={site.solar.capacity_kw}
            min={0}
            step="any"
          />
          <NumberField
            path="site.solar.derate_fraction"
            label="Solar derate fraction (0–1)"
            value={site.solar.derate_fraction}
            min={0}
            max={1}
            step="any"
          />
          <CheckField
            path="site.solar.net_metering_enabled"
            label="Net metering enabled"
            checked={site.solar.net_metering_enabled}
            onChange={(value) => {
              state.editSite((d) => {
                d.solar.net_metering_enabled = value;
              });
            }}
          />
          <SectionErrors prefix="site.solar" />
        </Card>
        <Card className="wizard-section">
          <h3>Battery storage</h3>
          <p className="field-detail">
            A zero-capacity battery must also have zero charge and discharge power.
          </p>
          <NumberField
            path="site.battery.capacity_kwh"
            label="Battery capacity (kWh)"
            value={site.battery.capacity_kwh}
            min={0}
            step="any"
          />
          <div className="form-grid">
            <NumberField
              path="site.battery.max_charge_kw"
              label="Maximum charge power (kW)"
              value={site.battery.max_charge_kw}
              min={0}
              step="any"
            />
            <NumberField
              path="site.battery.max_discharge_kw"
              label="Maximum discharge power (kW)"
              value={site.battery.max_discharge_kw}
              min={0}
              step="any"
            />
          </div>
          <SectionErrors prefix="site.battery" />
        </Card>
      </div>
      <Card className="wizard-section">
        <div className="section-header">
          <div>
            <h3>Storage and inverter limits</h3>
            <p className="field-detail">
              Every strategy starts from the same SOC and must restore that energy inside the day.
            </p>
          </div>
        </div>
        <div className="form-grid">
          <NumberField
            path="site.battery.initial_soc_percent"
            label="Initial state of charge (%)"
            value={site.battery.initial_soc_percent}
            min={0}
            max={100}
            step="any"
          />
          <NumberField
            path="site.battery.reserve_soc_percent"
            label="On-grid reserve (%)"
            value={site.battery.reserve_soc_percent}
            min={0}
            max={100}
            step="any"
            hint="Reserve is available during outages."
          />
          <NumberField
            path="site.battery.round_trip_efficiency"
            label="Round-trip efficiency fraction (0–1)"
            value={site.battery.round_trip_efficiency}
            min={0}
            max={1}
            step="any"
          />
          <NumberField
            path="site.inverter_ac_limit_kw"
            label="Hybrid inverter AC output limit (kW)"
            value={site.inverter_ac_limit_kw}
            min={0}
            step="any"
          />
        </div>
        <details className="advanced-fields">
          <summary>Physical SOC bounds and wear estimate</summary>
          <div className="form-grid">
            <NumberField
              path="site.battery.minimum_soc_percent"
              label="Physical minimum SOC (%)"
              value={site.battery.minimum_soc_percent}
              min={0}
              max={100}
              step="any"
            />
            <NumberField
              path="site.battery.maximum_soc_percent"
              label="Physical maximum SOC (%)"
              value={site.battery.maximum_soc_percent}
              min={0}
              max={100}
              step="any"
            />
            <NumberField
              path="site.battery.wear_cost_per_kwh"
              label={`Wear estimate (${site.tariff.currency}/kWh throughput)`}
              value={site.battery.wear_cost_per_kwh}
              min={0}
              step="any"
            />
          </div>
        </details>
      </Card>
    </>
  );
}
