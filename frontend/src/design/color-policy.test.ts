// @vitest-environment node
import { readdirSync, readFileSync } from 'node:fs';
import { basename, join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { logoSvg } from './logo';
import { tokens } from './tokens';

function sources(directory: string): string[] {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const path = join(directory, entry.name);
    return entry.isDirectory() ? sources(path) : /\.(?:ts|tsx|css)$/.test(entry.name) ? [path] : [];
  });
}
describe('single source of color truth', () => {
  it('rejects raw colors and built-in palette shortcuts outside tokens.ts', () => {
    const files = [
      ...sources(resolve('src')),
      resolve('index.html'),
      resolve('tailwind.config.ts'),
    ];
    const violations: string[] = [];
    const forbidden =
      /#[\da-f]{3,8}\b|\b(?:rgb|rgba|hsl|hsla|oklch)\s*\(|\b(?:bg|text|border|ring|outline|fill|stroke)-(?:white|black|(?:slate|gray|zinc|neutral|stone|red|blue|green|amber|orange|yellow|cyan|sky|indigo|violet|purple|pink)-\d{2,3})\b/gi;
    for (const file of files) {
      if (basename(file) === 'tokens.ts') continue;
      const matches = readFileSync(file, 'utf-8').match(forbidden);
      if (matches) violations.push(`${file}: ${matches.join(', ')}`);
    }
    expect(violations).toEqual([]);
  });
  it('supporting blueprint fills and energy semantics remain exact', () => {
    const blueprint = readFileSync(resolve('../docs/BLUEPRINT.md'), 'utf-8').toUpperCase();
    for (const name of [
      'supportBlue',
      'secondary',
      'highlight',
      'soft',
      'fill',
      'page',
      'midnight',
      'body',
      'muted',
      'solar',
      'battery',
      'grid',
      'peak',
    ] as const)
      expect(blueprint).toContain(tokens.colors[name]);
  });
  it('matches the user-approved M8b text and brand roles', () => {
    const approved = readFileSync(resolve('../docs/ASSUMPTIONS.md'), 'utf-8').split(
      '## M8b: Color refinement',
    )[1];
    expect(approved).toBeDefined();
    const rows = new Map(
      [...(approved ?? '').matchAll(/^\| `([A-Za-z]+)` \| `(#[\dA-F]{6})` \|/gm)].map((match) => [
        match[1],
        match[2],
      ]),
    );
    for (const role of ['primary', 'accent', 'heading', 'body', 'muted', 'textAccent'] as const)
      expect(rows.get(role)).toBe(tokens.colors[role]);
  });
  it('midnight is confined to logo geometry and never becomes text', () => {
    const files = sources(resolve('src'));
    const violations = files
      .filter((file) => !['tokens.ts', 'logo.ts', 'color-policy.test.ts'].includes(basename(file)))
      .filter((file) => {
        const contents = readFileSync(file, 'utf-8');
        return /tokens\.colors\.midnight|var\(--midnight\)/.test(contents);
      });
    expect(violations).toEqual([]);
  });
  it('favicon and logo derive all paint values from the token set', () => {
    const paint = [...logoSvg().matchAll(/(?:fill|stroke)="([^"]+)"/g)].map((match) => match[1]);
    const allowed = new Set<string>([...Object.values(tokens.colors), 'none']);
    expect(paint.length).toBeGreaterThan(0);
    expect(paint.every((value) => value !== undefined && allowed.has(value))).toBe(true);
    expect(logoSvg()).toContain('viewBox="0 0 48 48"');
  });
});
