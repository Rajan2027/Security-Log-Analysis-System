import { useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';

import { ApiError } from '../api/client';
import { useEvent } from '../api/events';
import SeverityBadge from '../components/SeverityBadge';
import { eventTypeLabel, formatUtc } from '../format';

function shift(iso: string, minutes: number): string {
  return new Date(new Date(iso).getTime() + minutes * 60_000).toISOString().slice(0, 19) + 'Z';
}

function show(value: unknown): string {
  return typeof value === 'string' ? value : JSON.stringify(value);
}

export default function EventDetailPage() {
  const id = Number(useParams().id);
  const location = useLocation();
  const query = useEvent(id);
  const [copied, setCopied] = useState(false);
  const back = (location.state as { from?: string } | null)?.from ?? '/events';

  if (!Number.isInteger(id) || (query.error instanceof ApiError && query.error.status === 404)) {
    return (
      <>
        <h1>Event not found</h1>
        <p>
          <Link to="/events">Back to events</Link>
        </p>
      </>
    );
  }
  if (query.isPending) {
    return (
      <p role="status" className="status-text">
        Loading…
      </p>
    );
  }
  if (query.isError) {
    return (
      <section className="status-panel" role="alert">
        <h1>Could not load this event</h1>
        <p>The server could not be reached.</p>
        <button type="button" className="button" onClick={() => void query.refetch()}>
          Try again
        </button>
      </section>
    );
  }

  const event = query.data;
  const q = (pairs: Record<string, string>) => `/events?${new URLSearchParams(pairs).toString()}`;
  const related: { label: string; to: string }[] = [];
  if (event.source_ip)
    related.push({
      label: `Events from ${event.source_ip}`,
      to: q({ source_ip: event.source_ip }),
    });
  if (event.username)
    related.push({
      label: `Events for user ${event.username}`,
      to: q({ username: event.username }),
    });
  if (event.hostname)
    related.push({
      label: `Events on host ${event.hostname}`,
      to: q({ hostname: event.hostname }),
    });
  related.push({
    label: `Events in the same upload (#${event.upload.id})`,
    to: q({ upload: String(event.upload.id) }),
  });
  related.push({
    label: 'Events within 5 minutes of this one',
    to: q({ from: shift(event.event_time, -5), to: shift(event.event_time, 5) }),
  });

  async function copy() {
    await navigator.clipboard.writeText(event.raw_line);
    setCopied(true);
  }

  const attributes = Object.entries(event.attributes);
  return (
    <section aria-labelledby="event-heading">
      <p>
        <Link to={back}>Back to results</Link>
      </p>
      <h1 id="event-heading">Event #{event.id}</h1>
      <p>
        <SeverityBadge severity={event.severity} />{' '}
        <strong>{eventTypeLabel(event.event_type)}</strong>
      </p>

      <h2>Raw log line</h2>
      <pre className="raw-line mono wrap">{event.raw_line}</pre>
      {event.raw_truncated && (
        <p className="notice">This line was longer than the 8 KiB limit and has been cut.</p>
      )}
      {typeof navigator !== 'undefined' && 'clipboard' in navigator && (
        <p>
          <button type="button" className="button button-secondary" onClick={() => void copy()}>
            Copy raw line
          </button>{' '}
          <span role="status" aria-live="polite">
            {copied ? 'Copied.' : ''}
          </span>
        </p>
      )}

      <h2>Parsed fields</h2>
      <dl className="summary-list">
        <dt>Time</dt>
        <dd>{formatUtc(event.event_time)}</dd>
        <dt>Host</dt>
        <dd>{event.hostname || '—'}</dd>
        <dt>Process</dt>
        <dd>
          {event.process ? `${event.process}${event.pid !== null ? `[${event.pid}]` : ''}` : '—'}
        </dd>
        <dt>User</dt>
        <dd className="wrap">{event.username || '—'}</dd>
        <dt>Source IP</dt>
        <dd className="mono">{event.source_ip ?? '—'}</dd>
        <dt>Protocol</dt>
        <dd>{event.protocol || '—'}</dd>
        <dt>Category</dt>
        <dd>{event.category}</dd>
        <dt>Event type</dt>
        <dd className="mono">{event.event_type}</dd>
        <dt>Message</dt>
        <dd className="wrap">{event.message}</dd>
        <dt>Log source</dt>
        <dd>{event.source_name}</dd>
        <dt>Origin</dt>
        <dd>
          Line {event.line_no} of{' '}
          <Link to={`/logs/uploads/${event.upload.id}`}>{event.upload.original_filename}</Link>
        </dd>
        <dt>Stored</dt>
        <dd>{formatUtc(event.ingested_at)}</dd>
      </dl>

      <h2>Extra details</h2>
      {attributes.length === 0 ? (
        <p>None recorded for this event.</p>
      ) : (
        <dl className="summary-list">
          {attributes.map(([key, value]) => (
            <div key={key} className="attr-row">
              <dt className="mono">{key}</dt>
              <dd className="wrap">{show(value)}</dd>
            </div>
          ))}
        </dl>
      )}

      <h2>Related events</h2>
      <ul>
        {related.map((link) => (
          <li key={link.to}>
            <Link to={link.to}>{link.label}</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
