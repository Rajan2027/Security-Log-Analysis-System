import type { Severity } from '../api/types';

const LABELS: Record<Severity, string> = {
  critical: 'Critical',
  high: 'High',
  medium: 'Medium',
  low: 'Low',
  info: 'Info',
};

/** A different SHAPE per level plus the word itself: never colour alone (WCAG 1.4.1). */
const SHAPES: Record<Severity, string> = {
  critical: 'M6 1 11 6 6 11 1 6Z', // diamond
  high: 'M6 1 11 10H1Z', // triangle
  medium: 'M2 2h8v8H2Z', // square
  low: 'M6 1a5 5 0 1 0 0 10A5 5 0 0 0 6 1Z', // filled circle
  info: 'M6 2a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z', // smaller circle (drawn as an outline)
};

export default function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className={`sev-badge sev-${severity}`}>
      <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true" focusable="false">
        <path
          d={SHAPES[severity]}
          fill={severity === 'info' ? 'none' : 'currentColor'}
          stroke="currentColor"
          strokeWidth="1.5"
        />
      </svg>
      {LABELS[severity]}
    </span>
  );
}
