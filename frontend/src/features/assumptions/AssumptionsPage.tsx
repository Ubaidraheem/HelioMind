import { Card } from '../../design/primitives/Card';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';

export function AssumptionsPage() {
  return (
    <div className="assumptions-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">CONTEXT, ALWAYS INCLUDED</p>
          <h1 tabIndex={-1}>A clearer view of the assumptions.</h1>
          <p className="page-description">
            What a simulated plan can tell you, and what it cannot.
          </p>
        </div>
        <SimulatedBadge />
      </div>
      <Card className="prose-card">
        <h2>All figures are simulated, with perfect-foresight weather</h2>
        <p>
          The forecast used to make each decision is also the weather used to replay it. Real
          forecasts will be less certain. Synthetic hot-day weather is an example, not a seasonal
          climate validation.
        </p>
        <h2>Read cost and comfort together</h2>
        <p>
          Gross bill is the simulated tariff bill. Inventory credit estimates the value of extra
          battery energy at the end of the day. Adjusted cost subtracts that credit; a negative
          adjusted cost is not income. Headline savings compare gross bills. Unmet comfort is
          reported as occupied intervals and degree-hours.
        </p>
        <h2>The same physical starting point</h2>
        <p>
          Plans use fifteen-minute intervals, a 24-hour day and a 48-hour weather window. Appliance
          start times are scheduled by shared deterministic rules, not optimized by the LP. Battery
          energy must be restored inside the plan, with charging and losses counted.
        </p>
        <h2>Estimates remain editable</h2>
        <p>
          Equipment sizes, tariffs, thermal parameters and economic values are documented estimates.
          Temperature-band compliance does not capture humidity, every comfort preference or
          real-world operating limits.
        </p>
        <a className="text-link" href="/assumptions.md" download="ASSUMPTIONS.md">
          Download the full assumptions specification
        </a>
      </Card>
    </div>
  );
}
