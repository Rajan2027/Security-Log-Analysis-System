import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import SeverityBadge from './SeverityBadge';

describe('SeverityBadge', () => {
  it('always shows the level as a word and hides the decorative shape from assistive technology', () => {
    const { container, getByText } = render(<SeverityBadge severity="critical" />);
    expect(getByText('Critical')).toBeInTheDocument();
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });

  it('uses a different shape for every level, so colour is never the only signal', () => {
    const shapes = (['critical', 'high', 'medium', 'low', 'info'] as const).map((level) => {
      const { container } = render(<SeverityBadge severity={level} />);
      return container.querySelector('path')!.getAttribute('d');
    });
    expect(new Set(shapes).size).toBe(5);
  });
});
