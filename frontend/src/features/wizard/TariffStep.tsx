import { useRef, useState, type PointerEvent } from 'react';
import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { Tabs } from '../../design/primitives/Tabs';
import type { Period } from '../../lib/domain';
import { useWizard } from './store';
import { ChoiceField, MinuteField, NumberField, SectionErrors, TextField } from './fields';
import { minutesLabel } from './validation';
import { mergePeriod, movePeakWindow, periodSlots, splitPeriod } from './tariff-window';

function PeakHandle({
  periods,
  index,
  side,
  onChange,
}: {
  periods: Period[];
  index: number;
  side: 'start' | 'end';
  onChange: (periods: Period[]) => void;
}) {
  const drag = useRef<{ periods: Period[]; index: number; side: 'start' | 'end' } | null>(null);
  const p = periods[index];
  function move(event: PointerEvent<HTMLButtonElement>) {
    const current = drag.current;
    const rect = event.currentTarget
      .closest('.peak-editor')
      ?.querySelector('.tariff-bar')
      ?.getBoundingClientRect();
    if (!current || !rect) return;
    const minute = Math.max(
      0,
      Math.min(
        current.side === 'start' ? 1425 : 1440,
        Math.round(((event.clientX - rect.left) / rect.width) * 96) * 15,
      ),
    );
    const p = current.periods[current.index];
    if (!p) return;
    const start = current.side === 'start' ? minute : p.window.start_minute;
    const end = current.side === 'end' ? minute : p.window.end_minute;
    if (start !== end) onChange(movePeakWindow(current.periods, current.index, start, end));
  }
  if (!p) return null;
  return (
    <button
      type="button"
      role="slider"
      className="peak-handle"
      style={{
        left: `${String((p.window[side === 'start' ? 'start_minute' : 'end_minute'] / 1440) * 100)}%`,
      }}
      aria-label={`${p.name} ${side} boundary`}
      aria-valuemin={0}
      aria-valuemax={side === 'start' ? 1425 : 1440}
      aria-valuenow={p.window[side === 'start' ? 'start_minute' : 'end_minute']}
      aria-valuetext={minutesLabel(p.window[side === 'start' ? 'start_minute' : 'end_minute'])}
      aria-describedby="peak-help"
      onPointerDown={(e) => {
        drag.current = { periods: structuredClone(periods), index, side };
        e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerMove={(event) => {
        move(event);
      }}
      onPointerUp={(e) => {
        drag.current = null;
        e.currentTarget.releasePointerCapture(e.pointerId);
      }}
      onPointerCancel={() => {
        drag.current = null;
      }}
      onKeyDown={(e) => {
        const value = p.window[side === 'start' ? 'start_minute' : 'end_minute'];
        let next = value;
        if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') next -= 15;
        else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') next += 15;
        else if (e.key === 'Home') next = 0;
        else if (e.key === 'End') next = side === 'start' ? 1425 : 1440;
        else return;
        e.preventDefault();
        next = Math.max(0, Math.min(side === 'start' ? 1425 : 1440, next));
        const start = side === 'start' ? next : p.window.start_minute;
        const end = side === 'end' ? next : p.window.end_minute;
        if (start !== end) onChange(movePeakWindow(periods, index, start, end));
      }}
    >
      <span className="sr-only">{side}</span>
    </button>
  );
}

function PeakBar({
  periods,
  onChange,
}: {
  periods: Period[];
  onChange: (value: Period[]) => void;
}) {
  const slots = periodSlots(periods);
  const valid =
    slots.every((key) => key >= 0) &&
    slots.every(
      (_, i) =>
        periods.filter((p) => {
          const t = i * 15;
          return p.window.end_minute > p.window.start_minute
            ? t >= p.window.start_minute && t < p.window.end_minute
            : t >= p.window.start_minute || t < p.window.end_minute;
        }).length === 1,
    );
  return (
    <div className="peak-editor">
      <p className="field-detail" id="peak-help">
        Drag a peak boundary, or focus it and press arrow keys (15 minutes), Home or End. Windows
        can cross midnight. Vacated intervals inherit the nearest neighbouring price.
      </p>
      <div className="tariff-bar" aria-label="24-hour tariff overview">
        {slots.map((key, i) => (
          <span
            key={i}
            className={`tariff-slot tariff-${periods[key]?.kind ?? 'unknown'}`}
            title={`${minutesLabel(i * 15)} · ${periods[key]?.name ?? 'Uncovered'}`}
          />
        ))}
        {valid &&
          periods.flatMap((p, index) =>
            p.kind === 'peak'
              ? (['start', 'end'] as const).map((side) => (
                  <PeakHandle
                    key={`${p.name}-${side}`}
                    periods={periods}
                    index={index}
                    side={side}
                    onChange={onChange}
                  />
                ))
              : [],
          )}
      </div>
      <div className="tariff-axis">
        <span>00:00</span>
        <span>06:00</span>
        <span>12:00</span>
        <span>18:00</span>
        <span>24:00</span>
      </div>
      <div className="tariff-legend">
        <span>
          <i className="tariff-off_peak" />
          Off-peak
        </span>
        <span>
          <i className="tariff-shoulder" />
          Shoulder
        </span>
        <span>
          <i className="tariff-peak" />
          Peak
        </span>
      </div>
      {!valid && (
        <p className="field-error">Fix gaps or overlaps in the rows below to enable dragging.</p>
      )}
    </div>
  );
}
export function TariffStep() {
  const state = useWizard();
  const [variant, setVariant] = useState('weekday');
  const site = state.site;
  if (!site) return null;
  const day = variant === 'weekend' ? 'weekend' : 'weekday';
  const periods = site.tariff[day];
  const path = `site.tariff.${day}`;
  return (
    <>
      <Card className="wizard-section">
        <div className="section-header">
          <div>
            <span className="eyebrow">MAKE THE PRICE SIGNAL CLEAR</span>
            <h3>Your 24-hour tariff</h3>
          </div>
          <Tabs
            label="Tariff day"
            value={day}
            onChange={setVariant}
            items={[
              { id: 'weekday', label: 'Weekday', content: null },
              { id: 'weekend', label: 'Weekend', content: null },
            ]}
          />
        </div>
        <PeakBar
          periods={periods}
          onChange={(value) => {
            state.editSite((d) => {
              d.tariff[day] = value;
            });
          }}
        />
        <SectionErrors prefix={path} />
        {periods.map((period, index) => {
          const p = `${path}.${String(index)}`;
          return (
            <div className="tariff-row" key={index}>
              <div className="form-grid">
                <TextField
                  path={`${p}.name`}
                  label={`Period ${String(index + 1)} name`}
                  value={period.name}
                  onChange={(value) => {
                    state.editSite((d) => {
                      const item = d.tariff[day][index];
                      if (item) item.name = value;
                    });
                  }}
                />
                <ChoiceField
                  path={`${p}.kind`}
                  label="Price category"
                  value={period.kind}
                  onChange={(value) => {
                    state.editSite((d) => {
                      const item = d.tariff[day][index];
                      if (item) item.kind = value as Period['kind'];
                    });
                  }}
                >
                  <option value="off_peak">Off-peak</option>
                  <option value="shoulder">Shoulder</option>
                  <option value="peak">Peak</option>
                </ChoiceField>
                <MinuteField
                  path={`${p}.window.start_minute`}
                  label="Period start"
                  value={period.window.start_minute}
                  onChange={(value) => {
                    state.editSite((d) => {
                      const item = d.tariff[day][index];
                      if (item) item.window.start_minute = value;
                    });
                  }}
                />
                <MinuteField
                  path={`${p}.window.end_minute`}
                  label="Period end"
                  value={period.window.end_minute}
                  end
                  onChange={(value) => {
                    state.editSite((d) => {
                      const item = d.tariff[day][index];
                      if (item) item.window.end_minute = value;
                    });
                  }}
                />
                <NumberField
                  path={`${p}.price_per_kwh`}
                  label={`Import price (${site.tariff.currency}/kWh)`}
                  value={period.price_per_kwh}
                  min={0}
                  step="any"
                />
              </div>
              <div className="inline-actions">
                <Button
                  variant="ghost"
                  onClick={() => {
                    state.editSite((d) => {
                      d.tariff[day] = splitPeriod(periods, index);
                    });
                  }}
                >
                  Split period
                </Button>
                <Button
                  variant="ghost"
                  disabled={periods.length < 2}
                  onClick={() => {
                    state.editSite((d) => {
                      d.tariff[day] = mergePeriod(periods, index);
                    });
                  }}
                >
                  Merge into previous price
                </Button>
              </div>
            </div>
          );
        })}
      </Card>
      <Card className="wizard-section">
        <h3>Billing details</h3>
        <div className="form-grid">
          <TextField
            path="site.tariff.name"
            label="Tariff name"
            value={site.tariff.name}
            onChange={(value) => {
              state.editSite((d) => {
                d.tariff.name = value;
              });
            }}
          />
          <TextField
            path="site.tariff.currency"
            label="Currency (three uppercase letters)"
            value={site.tariff.currency}
            onChange={(value) => {
              state.editSite((d) => {
                d.tariff.currency = value;
              });
            }}
          />
          <NumberField
            path="site.tariff.export_price_per_kwh"
            label="Export price per kWh"
            value={site.tariff.export_price_per_kwh}
            min={0}
            step="any"
          />
          <NumberField
            path="site.tariff.monthly_demand_charge_per_kw"
            label="Monthly demand charge per kW"
            value={site.tariff.monthly_demand_charge_per_kw}
            min={0}
            step="any"
          />
          <NumberField
            path="site.tariff.prior_month_to_date_peak_kw"
            label="Prior monthly maximum 15-minute kW"
            value={site.tariff.prior_month_to_date_peak_kw}
            min={0}
            step="any"
          />
        </div>
        <p className="field-detail">
          Demand charge is based on the monthly maximum 15-minute kW, pro-rated to this one-day
          plan. Prices are editable estimates.
        </p>
        <SectionErrors prefix="site.tariff" />
      </Card>
    </>
  );
}
