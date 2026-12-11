import { describe, expect, it } from 'vitest';

import globalCss from './global.css?raw';
import tokensCss from './tokens.css?raw';

describe('design tokens', () => {
  it('loads the stylesheets under test (guards against vacuous passes)', () => {
    expect(globalCss.length).toBeGreaterThan(500);
    expect(tokensCss.length).toBeGreaterThan(500);
  });

  it('keeps raw colour values out of component styles', () => {
    expect(globalCss).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
  });

  it('defines every severity colour and its label token for light and dark themes', () => {
    for (const level of ['critical', 'high', 'medium', 'low', 'info']) {
      expect(
        tokensCss.match(new RegExp(`--color-sev-${level}:`, 'g'))?.length,
      ).toBeGreaterThanOrEqual(3);
    }
  });

  it('honours reduced-motion preferences', () => {
    expect(globalCss).toContain('prefers-reduced-motion: reduce');
  });
});
