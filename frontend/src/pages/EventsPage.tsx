import { useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';

import { ApiError } from '../api/client';
import { useEvents, useFacets } from '../api/events';
import { useAuth } from '../auth/AuthContext';
import Pagination from '../components/Pagination';
import SeverityBadge from '../components/SeverityBadge';
import {
  DEFAULT_ORDERING,
  SORTABLE,
  activeChips,
  ariaSort,
  nextOrdering,
  readFilters,
  toInputDate,
  toParams,
  toUrlDate,
} from '../events/filters';
import type { FilterState } from '../events/filters';
import { eventTypeLabel, formatUtc } from '../format';

const COLUMNS: { field: (typeof SORTABLE)[number]; label: string }[] = [
  { field: 'event_time', label: 'Time (UTC)' },
  { field: 'severity', label: 'Severity' },
  { field: 'event_type', label: 'Type' },
  { field: 'hostname', label: 'Host' },
  { field: 'username', label: 'User' },
  { field: 'source_ip', label: 'Source IP' },
];

function problemText(error: unknown): string | null {
  if (!(error instanceof ApiError)) return null;
  if (error.code === 'validation_error' && error.fields) {
    return Object.entries(error.fields)
      .map(
        ([field, messages]) =>
          `${field.replace('_', ' ')}: ${Array.isArray(messages) ? messages.join(' ') : String(messages)}`,
      )
      .join(' ');
  }
  if (error.status === 400 || error.code === 'query_timeout') return error.message;
  return null;
}

export default function EventsPage() {
  const { user } = useAuth();
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const facets = useFacets();
  const search = params.toString();
  const events = useEvents(search);

  const applied = useMemo(() => readFilters(params), [params]);
  const ordering = params.get('ordering') ?? DEFAULT_ORDERING;
  const page = Math.max(1, Number(params.get('page')) || 1);

  // The form edits a draft; "Search" copies it into the URL.
  const [draft, setDraft] = useState<FilterState>(applied);
  const [draftFor, setDraftFor] = useState(search);
  const [formError, setFormError] = useState<string | null>(null);
  if (draftFor !== search) {
    // The URL changed (a chip, the back button, a link): start the form again from it.
    setDraftFor(search);
    setDraft(applied);
  }

  const set = <K extends keyof FilterState>(key: K, value: FilterState[K]) =>
    setDraft((current) => ({ ...current, [key]: value }));

  function go(state: FilterState, nextOrder: string | null) {
    setParams(toParams(state, nextOrder));
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (draft.q !== '' && draft.q.length < 3) {
      setFormError('Enter at least 3 characters to search the message text.');
      return;
    }
    setFormError(null);
    go(draft, ordering);
  }

  function removeChip(key: string, value?: string) {
    const next = { ...applied };
    if (key === 'severity') next.severity = applied.severity.filter((s) => s !== value);
    else (next as Record<string, unknown>)[key] = '';
    go(next, ordering);
  }

  const sourceName = facets.data?.sources.find((s) => String(s.id) === applied.source)?.name;
  const chips = activeChips(applied, {
    source: sourceName,
    eventType: applied.event_type ? eventTypeLabel(applied.event_type) : undefined,
  });
  const hrefFor = (target: number) => {
    const next = new URLSearchParams(params);
    next.set('page', String(target));
    return `/events?${next.toString()}`;
  };
  const here = location.pathname + location.search;

  const data = events.data;
  const serverProblem = events.isError ? problemText(events.error) : null;
  const pageSize = data?.page_size ?? 50;
  const lastPage = data ? Math.max(1, Math.floor(data.window_limit / pageSize)) : undefined;
  const from = data && data.count > 0 ? (data.page - 1) * pageSize + 1 : 0;
  const to = data ? Math.min(data.page * pageSize, data.count) : 0;

  return (
    <section aria-labelledby="events-heading">
      <h1 id="events-heading">Events</h1>

      <form className="filter-form" onSubmit={onSubmit} noValidate aria-label="Search events">
        <div className="filter-grid">
          <div className="field">
            <label htmlFor="f-from">From (UTC)</label>
            <input
              id="f-from"
              type="datetime-local"
              value={toInputDate(draft.from)}
              onChange={(e) => set('from', toUrlDate(e.target.value))}
            />
          </div>
          <div className="field">
            <label htmlFor="f-to">To (UTC)</label>
            <input
              id="f-to"
              type="datetime-local"
              value={toInputDate(draft.to)}
              onChange={(e) => set('to', toUrlDate(e.target.value))}
            />
          </div>
          <div className="field">
            <label htmlFor="f-ip">Source IP or network</label>
            <input
              id="f-ip"
              type="text"
              value={draft.source_ip}
              placeholder="203.0.113.5 or 203.0.113.0/24"
              onChange={(e) => set('source_ip', e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="f-user">Username</label>
            <input
              id="f-user"
              type="text"
              value={draft.username}
              onChange={(e) => set('username', e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="f-host">Host name</label>
            <input
              id="f-host"
              type="text"
              value={draft.hostname}
              onChange={(e) => set('hostname', e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="f-type">Event type</label>
            <select
              id="f-type"
              value={draft.event_type}
              onChange={(e) => set('event_type', e.target.value)}
            >
              <option value="">Any type</option>
              {facets.data?.event_types.map((t) => (
                <option key={t.value} value={t.value}>
                  {eventTypeLabel(t.value)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="f-source">Log source</label>
            <select
              id="f-source"
              value={draft.source}
              onChange={(e) => set('source', e.target.value)}
            >
              <option value="">Any source</option>
              {facets.data?.sources.map((s) => (
                <option key={s.id} value={String(s.id)}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="f-q">Message contains</label>
            <input
              id="f-q"
              type="search"
              value={draft.q}
              aria-describedby="f-q-hint"
              onChange={(e) => set('q', e.target.value)}
            />
            <p id="f-q-hint" className="hint">
              At least 3 characters; not case-sensitive.
            </p>
          </div>
          <fieldset className="field severity-field">
            <legend>Severity</legend>
            {(facets.data?.severities ?? []).map((s) => (
              <label key={s.value} className="check">
                <input
                  type="checkbox"
                  checked={draft.severity.includes(s.value)}
                  onChange={(e) =>
                    set(
                      'severity',
                      e.target.checked
                        ? [...draft.severity, s.value]
                        : draft.severity.filter((v) => v !== s.value),
                    )
                  }
                />
                {s.label}
              </label>
            ))}
          </fieldset>
        </div>
        {formError && (
          <p role="alert" className="form-error">
            <strong>Error:</strong> {formError}
          </p>
        )}
        <div className="filter-actions">
          <button type="submit" className="button">
            Search
          </button>
          <button
            type="button"
            className="button button-secondary"
            onClick={() => {
              setFormError(null);
              setParams(new URLSearchParams());
            }}
          >
            Clear all
          </button>
        </div>
      </form>

      {chips.length > 0 && (
        <ul className="chips" aria-label="Active filters">
          {chips.map((chip) => (
            <li key={`${chip.key}-${chip.value ?? ''}`}>
              <button
                type="button"
                className="chip"
                onClick={() => removeChip(chip.key, chip.value)}
                aria-label={`Remove filter: ${chip.label}`}
              >
                {chip.label} <span aria-hidden="true">×</span>
              </button>
            </li>
          ))}
        </ul>
      )}

      {events.isPending && (
        <p role="status" className="status-text">
          Loading events…
        </p>
      )}
      {events.isError && (
        <section className="status-panel" role="alert">
          <h2>{serverProblem ? 'This search could not be run' : 'Could not load events'}</h2>
          <p>{serverProblem ?? 'The server could not be reached.'}</p>
          {!serverProblem && (
            <button type="button" className="button" onClick={() => void events.refetch()}>
              Try again
            </button>
          )}
        </section>
      )}

      {data && (
        <>
          <p role="status" aria-live="polite" className="result-count">
            {data.count === 0
              ? '0 events'
              : `Showing ${from.toLocaleString()}–${to.toLocaleString()} of ${data.count.toLocaleString()} events`}
          </p>
          {data.count > data.window_limit && (
            <p className="notice">
              Only the first {data.window_limit.toLocaleString()} results can be paged through.
              Narrow the time range or add filters to see the rest.
            </p>
          )}
          {data.count === 0 ? (
            <p>
              {chips.length > 0 ? (
                <>No events match these filters. </>
              ) : (
                <>
                  No events have been stored yet.{' '}
                  {user?.role !== 'viewer' && <Link to="/logs/upload">Upload a log</Link>}
                </>
              )}
            </p>
          ) : (
            <>
              <div className="table-wrap">
                <table className="data-table events-table">
                  <caption className="visually-hidden">
                    Events, {ordering.startsWith('-') ? 'descending' : 'ascending'} order
                  </caption>
                  <thead>
                    <tr>
                      {COLUMNS.map((column) => (
                        <th
                          key={column.field}
                          scope="col"
                          aria-sort={ariaSort(column.field, ordering)}
                        >
                          <button
                            type="button"
                            className="sort-button"
                            onClick={() => go(applied, nextOrdering(column.field, ordering))}
                          >
                            {column.label}
                            <span aria-hidden="true">
                              {ordering === column.field
                                ? ' ▲'
                                : ordering === `-${column.field}`
                                  ? ' ▼'
                                  : ''}
                            </span>
                          </button>
                        </th>
                      ))}
                      <th scope="col">Message</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.map((row) => (
                      <tr key={row.id}>
                        <td className="nowrap">
                          <Link to={`/events/${row.id}`} state={{ from: here }}>
                            {formatUtc(row.event_time)}
                          </Link>
                        </td>
                        <td>
                          <SeverityBadge severity={row.severity} />
                        </td>
                        <td>{eventTypeLabel(row.event_type)}</td>
                        <td>{row.hostname || '—'}</td>
                        <td className="wrap">{row.username || '—'}</td>
                        <td className="mono">{row.source_ip ?? '—'}</td>
                        <td className="wrap clamp">
                          {row.message}
                          {row.message_truncated ? '…' : ''}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination
                page={page}
                pageSize={pageSize}
                count={data.count}
                hrefFor={hrefFor}
                lastPage={lastPage}
              />
            </>
          )}
        </>
      )}
    </section>
  );
}
