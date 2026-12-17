import { describe, expect, it } from 'vitest';

import {
  EMPTY_FILTERS,
  activeChips,
  ariaSort,
  nextOrdering,
  readFilters,
  toInputDate,
  toParams,
  toUrlDate,
} from './filters';

describe('filters in the URL', () => {
  it('round-trips every filter, repeating severity', () => {
    const state = {
      ...EMPTY_FILTERS,
      from: '2026-12-04T05:00:00Z',
      severity: ['low', 'high'],
      source_ip: '203.0.113.0/24',
      q: 'failed',
    };
    const params = toParams(state, 'severity');
    expect(params.getAll('severity')).toEqual(['low', 'high']);
    expect(params.get('ordering')).toBe('severity');
    expect(readFilters(params)).toEqual(state);
  });

  it('leaves empty filters and the default ordering out of the URL', () => {
    expect(toParams(EMPTY_FILTERS, '-event_time').toString()).toBe('');
  });

  it('treats the date inputs as UTC', () => {
    expect(toUrlDate('2026-12-04T05:12')).toBe('2026-12-04T05:12:00Z');
    expect(toInputDate('2026-12-04T05:12:00Z')).toBe('2026-12-04T05:12');
    expect(toUrlDate('')).toBe('');
  });

  it('toggles the sort direction and reports aria-sort', () => {
    expect(nextOrdering('severity', '-event_time')).toBe('severity');
    expect(nextOrdering('severity', 'severity')).toBe('-severity');
    expect(ariaSort('event_time', '-event_time')).toBe('descending');
    expect(ariaSort('event_time', 'event_time')).toBe('ascending');
    expect(ariaSort('severity', '-event_time')).toBe('none');
  });

  it('describes active filters as removable chips', () => {
    const chips = activeChips(
      { ...EMPTY_FILTERS, severity: ['low', 'high'], username: 'root', upload: '7' },
      {},
    );
    expect(chips.map((c) => c.label)).toEqual([
      'Severity: low',
      'Severity: high',
      'User: root',
      'Upload #7',
    ]);
  });
});
