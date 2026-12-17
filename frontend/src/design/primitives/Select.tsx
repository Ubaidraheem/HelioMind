import { forwardRef, useId, type SelectHTMLAttributes } from 'react';
import { ChevronDown } from 'lucide-react';

type Props = SelectHTMLAttributes<HTMLSelectElement> & {
  label: string;
  hint?: string;
  error?: string;
};
export const Select = forwardRef<HTMLSelectElement, Props>(function Select(
  { label, hint, error, id, className = '', ...props },
  ref,
) {
  const autoId = useId();
  const fieldId = id ?? autoId;
  const detail = error ?? hint;
  return (
    <div className={`field ${className}`}>
      <label htmlFor={fieldId}>{label}</label>
      <div className="select-wrap">
        <select
          {...props}
          ref={ref}
          id={fieldId}
          aria-invalid={error ? true : undefined}
          aria-describedby={detail ? `${fieldId}-detail` : undefined}
        />
        <ChevronDown size={16} aria-hidden="true" />
      </div>
      {detail && (
        <p id={`${fieldId}-detail`} className="field-detail" role={error ? 'alert' : undefined}>
          {detail}
        </p>
      )}
    </div>
  );
});
