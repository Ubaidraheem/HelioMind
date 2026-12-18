import { Link } from 'react-router-dom';
import { Menu, BookOpen } from 'lucide-react';
import { Button } from '../design/primitives/Button';
import { Select } from '../design/primitives/Select';
import { useToast } from '../design/primitives/toast-context';
import { useScenarios } from './scenario-context';
import { useWizard } from '../features/wizard/store';

export function TopBar({ openMenu }: { openMenu: () => void }) {
  const { scenarios, selected, selectedId, select, loading, error, retry } = useScenarios();
  const { summary, run } = useWizard();
  const { notify } = useToast();
  return (
    <header className="topbar">
      <div className="topbar-context">
        <Button
          variant="ghost"
          className="menu-toggle"
          aria-label="Open navigation"
          onClick={openMenu}
        >
          <Menu size={22} aria-hidden="true" />
        </Button>
        <span className="topbar-eyebrow">YOUR ENERGY WORKSPACE</span>
        <span className="topbar-location">Plan with perspective.</span>
      </div>
      <div className="topbar-actions">
        <div className="scenario-control">
          <Select
            id="scenario-switcher"
            label="Recent scenarios"
            value={
              selected?.id ??
              (selectedId === 'demo'
                ? 'demo'
                : summary || (selectedId === 'draft' && scenarios.length)
                  ? 'draft'
                  : '')
            }
            disabled={loading || (!summary && scenarios.length === 0)}
            onChange={(event) => {
              const value = event.currentTarget.value;
              select(value);
              const name = scenarios.find((item) => item.id === value)?.name;
              if (name) notify(`Switched to ${name}.`);
            }}
          >
            {(summary || (selectedId === 'draft' && scenarios.length > 0)) && (
              <option value="draft">{summary ? run.name + ' · Setup' : 'Setup comparison'}</option>
            )}
            {(summary || scenarios.length > 0) && (
              <option value="demo">Household offline demo</option>
            )}
            {scenarios.length === 0 && !summary && (
              <option value="">
                {loading
                  ? 'Loading scenarios…'
                  : error
                    ? 'Scenarios unavailable'
                    : 'No saved scenarios'}
              </option>
            )}
            {scenarios.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </Select>
          {error && (
            <div className="scenario-error">
              <span role="alert">{error}</span>
              <button type="button" onClick={retry}>
                Retry
              </button>
            </div>
          )}
        </div>
        <Link
          to="/assumptions"
          className="icon-link assumptions-link"
          aria-label="Assumptions summary"
          title="Assumptions summary"
        >
          <BookOpen size={20} aria-hidden="true" />
        </Link>
        <span className="workspace-avatar" aria-label="Local workspace">
          H
        </span>
      </div>
    </header>
  );
}
