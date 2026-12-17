import { NavLink } from 'react-router-dom';
import { useId } from 'react';
import { ArrowUpRight, Palette, Sun } from 'lucide-react';
import { LogoMark } from '../design/LogoMark';
import { workspaceScreens } from './navigation';

export function Sidebar({ close }: { close: () => void }) {
  const brandId = useId();
  const groups = [...new Set(workspaceScreens.map((screen) => screen.group))];
  return (
    <aside className="sidebar" aria-label="Workspace sidebar">
      <NavLink to="/" className="brand" aria-labelledby={brandId} onClick={close}>
        <LogoMark />
        <span className="brand-word" id={brandId}>
          HelioMind <span>ENERGY, IN BALANCE</span>
        </span>
      </NavLink>
      <nav aria-label="Main navigation">
        {groups.map((group) => (
          <div className="nav-group" key={group}>
            <p className="nav-group-label">{group}</p>
            {workspaceScreens
              .filter((screen) => screen.group === group)
              .map((screen) => (
                <NavLink
                  key={screen.path}
                  to={screen.path}
                  end
                  aria-label={screen.label}
                  title={screen.label}
                  className={({ isActive }) => `nav-link ${isActive ? 'nav-active' : ''}`}
                  onClick={close}
                >
                  <screen.icon size={19} strokeWidth={1.7} aria-hidden="true" />
                  <span className="nav-label">{screen.label}</span>
                </NavLink>
              ))}
          </div>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <div className="sidebar-note">
          <span className="small-orbit" aria-hidden="true">
            <Sun size={18} />
          </span>
          <p>
            Thoughtful energy.
            <br />
            <strong>A more comfortable day.</strong>
          </p>
          <ArrowUpRight size={16} aria-hidden="true" />
        </div>
        <NavLink
          to="/design"
          className={({ isActive }) => `nav-link ${isActive ? 'nav-active' : ''}`}
          aria-label="Design system"
          title="Design system"
          onClick={close}
        >
          <Palette size={18} aria-hidden="true" />
          <span className="nav-label">Design system</span>
        </NavLink>
      </div>
    </aside>
  );
}
