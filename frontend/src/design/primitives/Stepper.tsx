export function Stepper({
  steps,
  current,
  onStepChange,
  canSelect,
}: {
  steps: readonly string[];
  current: number;
  onStepChange?: (index: number) => void;
  canSelect?: (index: number) => boolean;
}) {
  return (
    <ol className="stepper" aria-label="Progress">
      {steps.map((label, index) => (
        <li
          key={label}
          aria-current={index === current ? 'step' : undefined}
          className={index < current ? 'step-complete' : ''}
        >
          {onStepChange ? (
            <button
              type="button"
              disabled={canSelect ? !canSelect(index) : undefined}
              onClick={() => {
                onStepChange(index);
              }}
            >
              <span className="step-number">{index + 1}</span> <span>{label}</span>
            </button>
          ) : (
            <span className="step-static">
              <span className="step-number">{index + 1}</span>
              <span>{label}</span>
            </span>
          )}
        </li>
      ))}
    </ol>
  );
}
