export function Stepper({
  steps,
  current,
  onStepChange,
}: {
  steps: readonly string[];
  current: number;
  onStepChange?: (index: number) => void;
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
