export function Skeleton({
  label = 'Loading',
  className = '',
}: {
  label?: string;
  className?: string;
}) {
  return (
    <div role="status" className={`skeleton ${className}`}>
      <span className="sr-only">{label}</span>
    </div>
  );
}
