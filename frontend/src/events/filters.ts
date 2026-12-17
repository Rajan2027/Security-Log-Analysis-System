/** Search filters live in the URL query string, so a search can be bookmarked and shared. */

export interface FilterState {
  from: string;
  to: string;
  severity: string[];
  source_ip: string;
  username: string;
  hostname: string;
  event_type: string;
  source: string;
  upload: string;
  q: string;
}

export const EMPTY_FILTERS: FilterState = {
  from: '',
  to: '',
  severity: [],
  source_ip: '',
  username: '',
  hostname: '',
  event_type: '',
  source: '',
  upload: '',
  q: '',
};

export const SORTABLE = [
  'event_time',
  'severity',
  'event_type',
  'hostname',
  'username',
  'source_ip',
] as const;
export const DEFAULT_ORDERING = '-event_time';

export function readFilters(params: URLSearchParams): FilterState {
  return {
    from: params.get('from') ?? '',
    to: params.get('to') ?? '',
    severity: params.getAll('severity'),
    source_ip: params.get('source_ip') ?? '',
    username: params.get('username') ?? '',
    hostname: params.get('hostname') ?? '',
    event_type: params.get('event_type') ?? '',
    source: params.get('source') ?? '',
    upload: params.get('upload') ?? '',
    q: params.get('q') ?? '',
  };
}

export function toParams(state: FilterState, ordering: string | null): URLSearchParams {
  const params = new URLSearchParams();
  for (const key of [
    'from',
    'to',
    'source_ip',
    'username',
    'hostname',
    'event_type',
    'source',
    'upload',
    'q',
  ] as const) {
    if (state[key] !== '') params.set(key, state[key]);
  }
  for (const value of state.severity) params.append('severity', value);
  if (ordering && ordering !== DEFAULT_ORDERING) params.set('ordering', ordering);
  return params;
}

/** The value of a <input type="datetime-local"> is UTC for this application ("2026-12-04T05:12"). */
export function toUrlDate(inputValue: string): string {
  return inputValue ? `${inputValue}:00Z` : '';
}

export function toInputDate(urlValue: string): string {
  return urlValue ? urlValue.slice(0, 16) : '';
}

export function nextOrdering(field: string, current: string): string {
  return current === field ? `-${field}` : field;
}

export function ariaSort(field: string, current: string): 'ascending' | 'descending' | 'none' {
  if (current === field) return 'ascending';
  if (current === `-${field}`) return 'descending';
  return 'none';
}

export interface Chip {
  key: string;
  value?: string;
  label: string;
}

export function activeChips(
  state: FilterState,
  labels: { source?: string; eventType?: string },
): Chip[] {
  const chips: Chip[] = [];
  if (state.from)
    chips.push({ key: 'from', label: `From ${state.from.slice(0, 16).replace('T', ' ')} UTC` });
  if (state.to)
    chips.push({ key: 'to', label: `To ${state.to.slice(0, 16).replace('T', ' ')} UTC` });
  for (const value of state.severity)
    chips.push({ key: 'severity', value, label: `Severity: ${value}` });
  if (state.source_ip) chips.push({ key: 'source_ip', label: `Source IP: ${state.source_ip}` });
  if (state.username) chips.push({ key: 'username', label: `User: ${state.username}` });
  if (state.hostname) chips.push({ key: 'hostname', label: `Host: ${state.hostname}` });
  if (state.event_type)
    chips.push({ key: 'event_type', label: `Type: ${labels.eventType ?? state.event_type}` });
  if (state.source)
    chips.push({ key: 'source', label: `Log source: ${labels.source ?? state.source}` });
  if (state.upload) chips.push({ key: 'upload', label: `Upload #${state.upload}` });
  if (state.q) chips.push({ key: 'q', label: `Message contains: ${state.q}` });
  return chips;
}
