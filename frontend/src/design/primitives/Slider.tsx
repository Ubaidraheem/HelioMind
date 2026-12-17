import { useId } from 'react';

export function Slider({
  label,
  value,
  onChange,
  min = 0,
  max = 100,
  step = 1,
  unit = '',
  disabled = false,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  step?: number;
  unit?: string;
  disabled?: boolean;
}) {
  const id = useId();
  return (
    <div className="field slider-field">
      <div className="slider-label">
        <label htmlFor={id}>{label}</label>
        <output htmlFor={id} className="figure">
          {value} {unit}
        </output>
      </div>
      <input
        id={id}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        disabled={disabled}
        aria-valuetext={`${String(value)} ${unit}`.trim()}
        onChange={(event) => {
          onChange(event.currentTarget.valueAsNumber);
        }}
      />
      <div className="slider-extents" aria-hidden="true">
        <span>
          {min} {unit}
        </span>
        <span>
          {max} {unit}
        </span>
      </div>
    </div>
  );
}
