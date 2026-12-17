import { tokens } from './tokens';

/** Trusted static geometry; the runtime logo and generated favicon share the same source. */
export function logoSvg(): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="none">
    <rect width="48" height="48" rx="14" fill="${tokens.colors.midnight}"/>
    <path d="M12 26a12 12 0 0 1 24 0" stroke="${tokens.colors.highlight}" stroke-width="3"/>
    <path d="m12 32 8-8 7 7 9-13" stroke="${tokens.colors.surface}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="24" cy="12" r="2" fill="${tokens.colors.solar}"/>
  </svg>`;
}
