import { useEffect, useRef, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import { X } from 'lucide-react';
import { tokens } from '../design/tokens';
import { Button } from '../design/primitives/Button';
import { ConnectionStatus } from '../features/connection/ConnectionStatus';
import { Sidebar } from './Sidebar';
import { TopBar } from './TopBar';
import { RouteBoundary } from './RouteBoundary';

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const reduced = useReducedMotion();
  const dialog = useRef<HTMLDivElement>(null);
  const appBody = useRef<HTMLDivElement>(null);
  const restoreMenuFocus = useRef(false);
  const previous = useRef(location.pathname);
  useEffect(() => {
    if (appBody.current) appBody.current.inert = menuOpen;
    if (!menuOpen) {
      if (restoreMenuFocus.current) {
        restoreMenuFocus.current = false;
        document.querySelector<HTMLButtonElement>('.menu-toggle')?.focus();
      }
      return;
    }
    dialog.current?.querySelector<HTMLButtonElement>('button')?.focus();
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = overflow;
    };
  }, [menuOpen]);
  useEffect(() => {
    const resize = () => {
      if (window.innerWidth > 600) setMenuOpen(false);
    };
    window.addEventListener('resize', resize);
    return () => {
      window.removeEventListener('resize', resize);
    };
  }, []);
  useEffect(() => {
    if (previous.current !== location.pathname) {
      previous.current = location.pathname;
      document.querySelector<HTMLElement>('main h1')?.focus();
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
  }, [location.pathname]);
  return (
    <div className={`app-shell ${menuOpen ? 'menu-open' : ''}`}>
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <div className="sidebar-container" aria-hidden={menuOpen || undefined}>
        <Sidebar
          close={() => {
            setMenuOpen(false);
          }}
        />
      </div>
      {menuOpen && (
        <div
          className="mobile-menu"
          ref={dialog}
          role="dialog"
          aria-modal="true"
          aria-label="Workspace navigation"
          onKeyDown={(event) => {
            if (event.key === 'Escape') {
              event.preventDefault();
              restoreMenuFocus.current = true;
              setMenuOpen(false);
            }
            if (event.key === 'Tab') {
              const controls = dialog.current?.querySelectorAll<HTMLElement>(
                'a[href],button:not([disabled])',
              );
              const first = controls?.[0];
              const last = controls?.[controls.length - 1];
              if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last?.focus();
              } else if (!event.shiftKey && document.activeElement === last) {
                event.preventDefault();
                first?.focus();
              }
            }
          }}
        >
          <Button
            variant="ghost"
            className="menu-close"
            aria-label="Close navigation"
            onClick={() => {
              restoreMenuFocus.current = true;
              setMenuOpen(false);
            }}
          >
            <X size={20} aria-hidden="true" />
          </Button>
          <Sidebar
            close={() => {
              setMenuOpen(false);
            }}
          />
        </div>
      )}
      <div className="app-body" ref={appBody} aria-hidden={menuOpen || undefined}>
        <TopBar
          openMenu={() => {
            setMenuOpen(true);
          }}
        />
        <main id="main-content" tabIndex={-1}>
          <motion.div
            key={location.pathname}
            initial={reduced ? false : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: reduced ? 0 : tokens.motion.route, ease: tokens.motion.ease }}
            data-reduced-motion={reduced ? 'true' : 'false'}
          >
            <RouteBoundary key={location.pathname}>
              <Outlet />
            </RouteBoundary>
          </motion.div>
        </main>
        <footer className="app-footer">
          <p>
            All figures are simulated, with perfect-foresight weather{' '}
            <Link to="/assumptions">
              Assumptions summary <span aria-hidden="true">↗</span>
            </Link>
          </p>
          <ConnectionStatus />
        </footer>
      </div>
    </div>
  );
}
