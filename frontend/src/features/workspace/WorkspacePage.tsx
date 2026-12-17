import { ArrowRight, BatteryCharging, Snowflake, Sun } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../../design/primitives/Badge';
import { Card } from '../../design/primitives/Card';
import { Button } from '../../design/primitives/Button';
import { EmptyState } from '../../design/primitives/EmptyState';
import { SimulatedBadge } from '../../design/primitives/SimulatedBadge';
import { useScenarios } from '../../app/scenario-context';
import type { WorkspaceScreen } from '../../app/navigation';

export function WorkspacePage({ screen }: { screen: WorkspaceScreen }) {
  const { selected, scenarios } = useScenarios();
  const navigate = useNavigate();
  return (
    <div className="workspace-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">THE BIGGER PICTURE</p>
          <h1 tabIndex={-1}>{screen.label}</h1>
          <p className="page-description">{screen.description}</p>
        </div>
        <Badge>Workspace preview</Badge>
      </div>
      <Card className="workspace-hero">
        <div className="hero-copy">
          <p className="eyebrow">SOLAR. STORAGE. COMFORT.</p>
          <h2>
            A calmer way
            <br />
            to plan energy.
          </h2>
          <p>
            One thoughtful view of the energy you use
            <br className="desktop-break" /> and the comfort you care about.
          </p>
          <div className="energy-legend">
            <span>
              <Sun size={16} className="solar-icon" aria-hidden="true" />
              Solar
            </span>
            <span>
              <BatteryCharging size={16} className="battery-icon" aria-hidden="true" />
              Storage
            </span>
            <span>
              <Snowflake size={16} className="comfort-icon" aria-hidden="true" />
              Comfort
            </span>
          </div>
        </div>
        <div className="hero-orbit" aria-hidden="true">
          <div className="orbit-ring orbit-outer" />
          <div className="orbit-ring orbit-middle" />
          <div className="orbit-center">
            <Sun size={44} strokeWidth={1.2} />
          </div>
          <span className="orbit-node node-solar">
            <Sun size={23} />
          </span>
          <span className="orbit-node node-storage">
            <BatteryCharging size={23} />
          </span>
          <span className="orbit-node node-comfort">
            <Snowflake size={23} />
          </span>
        </div>
      </Card>
      <Card className="plan-empty">
        <div className="section-header">
          <div>
            <span className="eyebrow">YOUR WORKSPACE</span>
            <h2>{selected ? selected.name : 'A fresh perspective starts here.'}</h2>
          </div>
          <SimulatedBadge />
        </div>
        {selected && (
          <p className="selected-context">
            {selected.date ?? 'Date not supplied'} ·{' '}
            {selected.mode?.replaceAll('_', ' ') ?? 'Mode not supplied'}
          </p>
        )}
        <EmptyState
          title={screen.emptyTitle}
          description="This view is not available yet. Choose a saved scenario above to set your workspace context. Figures will appear here when this view is ready."
          icon={<screen.icon size={30} strokeWidth={1.4} />}
          action={
            <Button
              variant="secondary"
              disabled={screen.path === '/reports' && scenarios.length === 0}
              onClick={() => {
                if (screen.path === '/reports')
                  document.getElementById('scenario-switcher')?.focus();
                else {
                  void navigate('/reports');
                }
              }}
            >
              {screen.path === '/reports'
                ? scenarios.length === 0
                  ? 'No saved scenarios yet'
                  : 'Choose a scenario'
                : 'Explore scenarios'}
              <ArrowRight size={16} aria-hidden="true" />
            </Button>
          }
        />
      </Card>
      <div className="workspace-principles">
        <span>
          <span className="principle-dot" />
          Comfort stays in the picture
        </span>
        <span>
          <span className="principle-dot" />
          Every decision has a reason
        </span>
        <span>
          <span className="principle-dot" />
          Assumptions stay visible
        </span>
      </div>
    </div>
  );
}
