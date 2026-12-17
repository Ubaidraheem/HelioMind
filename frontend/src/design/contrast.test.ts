import { describe, expect, it } from 'vitest';
import { contrastRatio, luminance } from './contrast';
import { textPairs, tokens } from './tokens';

describe('WCAG sRGB contrast', () => {
  it.each(textPairs)('$name passes AA normal text without threshold rounding', (pair) => {
    expect(contrastRatio(pair.foreground, pair.background)).toBeGreaterThanOrEqual(4.5);
  });
  it('relative luminance and ratio obey symmetry and identity', () => {
    expect(luminance(tokens.colors.surface)).toBe(1);
    expect(contrastRatio(tokens.colors.primary, tokens.colors.primary)).toBe(1);
    expect(contrastRatio(tokens.colors.surface, tokens.colors.primary)).toBe(
      contrastRatio(tokens.colors.primary, tokens.colors.surface),
    );
    expect(() => luminance('invalid')).toThrow();
  });
  it('focus and input-boundary pairs pass non-text contrast', () => {
    expect(contrastRatio(tokens.colors.primary, tokens.colors.page)).toBeGreaterThanOrEqual(3);
    expect(contrastRatio(tokens.colors.muted, tokens.colors.surface)).toBeGreaterThanOrEqual(3);
  });
  it('muted text passes on the worst-case 96% frosted surface over page tint', () => {
    const backdrop = tokens.colors.page;
    const channels = [1, 3, 5].map((offset) =>
      Math.floor(255 * 0.96 + Number.parseInt(backdrop.slice(offset, offset + 2), 16) * 0.04)
        .toString(16)
        .padStart(2, '0'),
    );
    const frosted = '#' + channels.join('');
    expect(contrastRatio(tokens.colors.muted, frosted)).toBeGreaterThanOrEqual(4.5);
  });
});
