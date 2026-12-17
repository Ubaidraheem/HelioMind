import { tokens } from './tokens';

export function applyDesignTokens(): void {
  const root = document.documentElement;
  for (const [name, value] of Object.entries(tokens.colors))
    root.style.setProperty(`--${name}`, value);
  for (const [name, value] of Object.entries(tokens.spacing))
    root.style.setProperty(`--space-${name}`, value);
  for (const [name, value] of Object.entries(tokens.typography))
    root.style.setProperty(`--text-${name}`, value);
  root.style.setProperty('--surface-glass', tokens.surfaces.glass);
  root.style.setProperty('--shadow-card', tokens.shadows.card);
  root.style.setProperty('--shadow-floating', tokens.shadows.floating);
  root.style.setProperty('--focus-ring-shadow', tokens.shadows.focus);
  root.style.setProperty('--radius-card', tokens.radii.card);
  root.style.setProperty('--radius-control', tokens.radii.control);
  root.style.setProperty('--sidebar-width', tokens.layout.sidebar);
  root.style.setProperty('--rail-width', tokens.layout.rail);
  root.style.setProperty('--content-width', tokens.layout.content);
}
