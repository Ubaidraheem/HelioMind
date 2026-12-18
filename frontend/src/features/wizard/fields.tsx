import { useContext, useId, useState, type InputHTMLAttributes, type ReactNode } from 'react';
import { AlertCircle, Plus, Trash2 } from 'lucide-react';
import { Select } from '../../design/primitives/Select';
import { Button } from '../../design/primitives/Button';
import { useWizard } from './store';
import { minutesLabel } from './validation';
import { FieldErrorsContext, useFieldError } from './field-errors';

export function LazyDetails({ title, children }: { title: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <details
      className="advanced-fields"
      onToggle={(event) => {
        setOpen(event.currentTarget.open);
      }}
    >
      <summary>{title}</summary>
      {open && children}
    </details>
  );
}

export function TextField({
  path,
  label,
  value,
  onChange,
  hint,
  type = 'text',
  ...props
}: {
  path: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  hint?: string;
  type?: string;
} & Omit<InputHTMLAttributes<HTMLInputElement>, 'onChange' | 'value' | 'type'>) {
  const id = useId();
  const error = useFieldError(path);
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        {...props}
        id={id}
        name={path}
        type={type}
        value={value}
        onChange={(event) => {
          onChange(event.currentTarget.value);
        }}
        aria-invalid={error ? true : undefined}
        aria-describedby={error || hint ? `${id}-detail` : undefined}
      />
      {(error || hint) && (
        <p id={`${id}-detail`} className={error ? 'field-error' : 'field-detail'}>
          {error ?? hint}
        </p>
      )}
    </div>
  );
}
export function NumberField({
  path,
  label,
  value,
  hint,
  onNumber,
  ...props
}: {
  path: string;
  label: string;
  value: number;
  hint?: string;
  onNumber?: (value: number) => void;
} & Omit<InputHTMLAttributes<HTMLInputElement>, 'onChange' | 'value' | 'type'>) {
  const state = useWizard();
  const id = useId();
  const error = useFieldError(path);
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        {...props}
        id={id}
        name={path}
        type="number"
        value={state.rawFields[path] ?? (Number.isFinite(value) ? value : '')}
        onChange={(event) => {
          const text = event.currentTarget.value;
          const n = Number(text);
          if (onNumber && text.trim() && Number.isFinite(n)) onNumber(n);
          else state.setNumber(path, text);
        }}
        aria-invalid={error ? true : undefined}
        aria-describedby={error || hint ? `${id}-detail` : undefined}
      />
      {(error || hint) && (
        <p id={`${id}-detail`} className={error ? 'field-error' : 'field-detail'}>
          {error ?? hint}
        </p>
      )}
    </div>
  );
}
export function ChoiceField({
  path,
  label,
  value,
  onChange,
  children,
  hint,
}: {
  path: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  children: ReactNode;
  hint?: string;
}) {
  const error = useFieldError(path);
  return (
    <Select
      label={label}
      name={path}
      value={value}
      onChange={(event) => {
        onChange(event.currentTarget.value);
      }}
      {...(error ? { error } : hint ? { hint } : {})}
    >
      {children}
    </Select>
  );
}
export function MinuteField({
  path,
  label,
  value,
  onChange,
  end = false,
}: {
  path: string;
  label: string;
  value: number;
  onChange: (value: number) => void;
  end?: boolean;
}) {
  return (
    <ChoiceField
      path={path}
      label={label}
      value={String(value)}
      onChange={(value) => {
        onChange(Number(value));
      }}
    >
      {Array.from({ length: end ? 97 : 96 }, (_, index) => index * 15).map((minute) => (
        <option key={minute} value={minute}>
          {minutesLabel(minute)}
        </option>
      ))}
    </ChoiceField>
  );
}
export function CheckField({
  path,
  label,
  checked,
  onChange,
  disabled = false,
  hint,
}: {
  path: string;
  label: string;
  checked: boolean;
  onChange: (value: boolean) => void;
  disabled?: boolean;
  hint?: string;
}) {
  const id = useId();
  const error = useFieldError(path);
  return (
    <div className="check-field">
      <label htmlFor={id}>
        <input
          id={id}
          name={path}
          type="checkbox"
          checked={checked}
          disabled={disabled}
          onChange={(event) => {
            onChange(event.currentTarget.checked);
          }}
        />
        {label}
      </label>
      {(error || hint) && <p className={error ? 'field-error' : 'field-detail'}>{error ?? hint}</p>}
    </div>
  );
}
export function SectionErrors({ prefix }: { prefix: string }) {
  const errors = useContext(FieldErrorsContext).filter(
    (error) => error.path === prefix || error.path.startsWith(prefix + '.'),
  );
  return errors.length ? (
    <div className="section-errors">
      <AlertCircle size={15} aria-hidden="true" />
      <ul>
        {errors.map((error) => (
          <li key={error.path}>{error.message}</li>
        ))}
      </ul>
    </div>
  ) : null;
}
export function WindowEditor({
  path,
  title,
  values,
  onChange,
  onAdd,
  onRemove,
}: {
  path: string;
  title: string;
  values: { start_minute: number; end_minute: number }[];
  onChange: (index: number, key: 'start_minute' | 'end_minute', value: number) => void;
  onAdd: () => void;
  onRemove: (index: number) => void;
}) {
  return (
    <div className="window-editor">
      <div className="section-header">
        <h4>{title}</h4>
        <Button variant="ghost" onClick={onAdd}>
          <Plus size={14} aria-hidden="true" />
          Add window
        </Button>
      </div>
      {values.length === 0 && <p className="field-detail">No windows for this day variant.</p>}
      {values.map((window, index) => (
        <div className="window-row" key={index}>
          <MinuteField
            path={`${path}.${String(index)}.start_minute`}
            label={`${title} window ${String(index + 1)} start`}
            value={window.start_minute}
            onChange={(value) => {
              onChange(index, 'start_minute', value);
            }}
          />
          <MinuteField
            path={`${path}.${String(index)}.end_minute`}
            label={`${title} window ${String(index + 1)} end`}
            value={window.end_minute}
            end
            onChange={(value) => {
              onChange(index, 'end_minute', value);
            }}
          />
          <Button
            variant="ghost"
            aria-label={`Remove ${title.toLowerCase()} window ${String(index + 1)}`}
            onClick={() => {
              onRemove(index);
            }}
          >
            <Trash2 size={15} aria-hidden="true" />
          </Button>
        </div>
      ))}
      <SectionErrors prefix={path} />
    </div>
  );
}
