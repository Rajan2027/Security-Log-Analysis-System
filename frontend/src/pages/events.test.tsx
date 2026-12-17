import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';

import {
  analyst,
  error,
  facets,
  makeEvent,
  makeEventPage,
  makeUpload,
  mockApi,
  ok,
  renderApp,
  viewer,
} from '../test/utils';

afterEach(() => vi.unstubAllGlobals());

const me = { 'GET /auth/me/': ok({ user: analyst }), 'GET /events/facets/': ok(facets) };
const lastQuery = (calls: { method: string; path: string }[]) => {
  const call = [...calls]
    .reverse()
    .find((c) => c.method === 'GET' && c.path.startsWith('/events/') && !c.path.includes('facets'));
  return new URLSearchParams(call?.path.split('?')[1] ?? '');
};
const rows = [
  makeEvent({ id: 1 }),
  makeEvent({
    id: 2,
    severity: 'info',
    event_type: 'auth.login_success',
    username: 'alice',
    source_ip: null,
    hostname: '',
    message: 'Accepted publickey for alice',
  }),
];

describe('events list', () => {
  it('shows events with every analyst-relevant column and a result count', async () => {
    mockApi({ ...me, 'GET /events/': ok(makeEventPage(rows)) });
    renderApp('/events');
    const table = await screen.findByRole('table');
    const first = within(table).getAllByRole('row')[1];
    expect(within(first).getByRole('link', { name: '2026-12-04 05:12:01 UTC' })).toHaveAttribute(
      'href',
      '/events/1',
    );
    expect(within(first).getByText('Low')).toBeInTheDocument();
    expect(within(first).getByText('Failed password')).toBeInTheDocument();
    expect(within(first).getByText('203.0.113.5')).toBeInTheDocument();
    expect(screen.getByText('Showing 1–2 of 2 events')).toBeInTheDocument();
    const second = within(table).getAllByRole('row')[2];
    expect(within(second).getByText('Info')).toBeInTheDocument();
    expect(within(second).getAllByText('—').length).toBeGreaterThanOrEqual(2); // no IP, no host
  });

  it('asks for the newest events with no filters when opened plainly', async () => {
    const { calls } = mockApi({ ...me, 'GET /events/': ok(makeEventPage(rows)) });
    renderApp('/events');
    await screen.findByRole('table');
    expect(calls.some((c) => c.path === '/events/')).toBe(true);
    expect(screen.getByRole('columnheader', { name: /Time \(UTC\)/ })).toHaveAttribute(
      'aria-sort',
      'descending',
    );
  });

  it('fills the form and the request from the URL', async () => {
    const { calls } = mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows)) });
    renderApp(
      '/events?source_ip=203.0.113.5&severity=low&severity=high&q=pass&from=2026-12-04T05:00:00Z',
    );
    await screen.findByRole('table');
    expect(screen.getByLabelText('Source IP or network')).toHaveValue('203.0.113.5');
    expect(screen.getByLabelText('Message contains')).toHaveValue('pass');
    expect(screen.getByLabelText('From (UTC)')).toHaveValue('2026-12-04T05:00');
    expect(await screen.findByLabelText('Low')).toBeChecked();
    expect(screen.getByLabelText('High')).toBeChecked();
    expect(screen.getByLabelText('Medium')).not.toBeChecked();
    const query = lastQuery(calls);
    expect(query.getAll('severity')).toEqual(['low', 'high']);
    expect(query.get('from')).toBe('2026-12-04T05:00:00Z');
  });

  it('applies the form as URL parameters, treating dates as UTC and resetting to page 1', async () => {
    const user = userEvent.setup();
    const { calls } = mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows)) });
    renderApp('/events?page=3');
    await screen.findByRole('table');
    await user.type(screen.getByLabelText('Source IP or network'), '203.0.113.0/24');
    await user.type(screen.getByLabelText('Username'), 'root');
    await user.type(screen.getByLabelText('Message contains'), 'failed');
    await user.click(await screen.findByLabelText('Low'));
    await user.click(screen.getByLabelText('High'));
    await user.selectOptions(screen.getByLabelText('Event type'), 'auth.failed_password');
    await user.selectOptions(screen.getByLabelText('Log source'), '2');
    await user.type(screen.getByLabelText('From (UTC)'), '2026-12-04T05:30');
    await user.click(screen.getByRole('button', { name: 'Search' }));
    await screen.findByRole('list', { name: 'Active filters' });
    const query = lastQuery(calls);
    expect(Object.fromEntries(query.entries())).toMatchObject({
      source_ip: '203.0.113.0/24',
      username: 'root',
      q: 'failed',
      event_type: 'auth.failed_password',
      source: '2',
      from: '2026-12-04T05:30:00Z',
    });
    expect(query.getAll('severity')).toEqual(['low', 'high']);
    expect(query.has('page')).toBe(false);
  });

  it('shows active filters as chips that can be removed one by one', async () => {
    const user = userEvent.setup();
    const { calls } = mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows)) });
    renderApp('/events?severity=low&severity=high&username=root');
    const chips = await screen.findByRole('list', { name: 'Active filters' });
    expect(within(chips).getAllByRole('button')).toHaveLength(3);
    await user.click(screen.getByRole('button', { name: 'Remove filter: Severity: low' }));
    const query = lastQuery(calls);
    expect(query.getAll('severity')).toEqual(['high']);
    expect(query.get('username')).toBe('root');
  });

  it('clears everything with one button', async () => {
    const user = userEvent.setup();
    const { calls } = mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows)) });
    renderApp('/events?severity=low&q=abc&ordering=severity');
    await screen.findByRole('table');
    await user.click(screen.getByRole('button', { name: 'Clear all' }));
    await screen.findByRole('table');
    expect(calls.at(-1)?.path).toBe('/events/');
    expect(screen.queryByRole('list', { name: 'Active filters' })).not.toBeInTheDocument();
  });

  it('refuses a too-short keyword without calling the server', async () => {
    const user = userEvent.setup();
    const { calls } = mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows)) });
    renderApp('/events');
    await screen.findByRole('table');
    const before = calls.length;
    await user.type(screen.getByLabelText('Message contains'), 'ab');
    await user.click(screen.getByRole('button', { name: 'Search' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('at least 3 characters');
    expect(calls.length).toBe(before);
  });

  it('sorts by a column and flips the direction on a second click', async () => {
    const user = userEvent.setup();
    const { calls } = mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows)) });
    renderApp('/events');
    await screen.findByRole('table');
    await user.click(screen.getByRole('button', { name: /^Severity/ }));
    expect(lastQuery(calls).get('ordering')).toBe('severity');
    expect(screen.getByRole('columnheader', { name: /Severity/ })).toHaveAttribute(
      'aria-sort',
      'ascending',
    );
    await user.click(screen.getByRole('button', { name: /^Severity/ }));
    expect(lastQuery(calls).get('ordering')).toBe('-severity');
    expect(screen.getByRole('columnheader', { name: /Severity/ })).toHaveAttribute(
      'aria-sort',
      'descending',
    );
  });

  it('keeps filters when moving between pages', async () => {
    mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows, { count: 120 })) });
    renderApp('/events?severity=low&page=2');
    expect(await screen.findByText('Page 2 of 3')).toBeInTheDocument();
    const next = screen.getByRole('link', { name: 'Next' });
    expect(next.getAttribute('href')).toContain('severity=low');
    expect(next.getAttribute('href')).toContain('page=3');
  });

  it('explains the result window and stops paging at its end', async () => {
    mockApi({ ...me, 'GET /events/*': ok(makeEventPage(rows, { count: 20000, page: 200 })) });
    renderApp('/events?page=200');
    expect(
      await screen.findByText(/Only the first 10,000 results can be paged through/),
    ).toBeInTheDocument();
    expect(screen.getByText('Page 200 of 200')).toBeInTheDocument();
    expect(screen.getByText('Next')).toHaveAttribute('aria-disabled', 'true');
  });
});

describe('events list: other states', () => {
  it('says so when a search matches nothing', async () => {
    mockApi({ ...me, 'GET /events/*': ok(makeEventPage([])) });
    renderApp('/events?username=nobody');
    expect(await screen.findByText(/No events match these filters/)).toBeInTheDocument();
    expect(screen.getByText('0 events')).toBeInTheDocument();
  });

  it('points to the upload page when nothing has been stored yet', async () => {
    mockApi({ ...me, 'GET /events/': ok(makeEventPage([])) });
    renderApp('/events');
    expect(await screen.findByText(/No events have been stored yet/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Upload a log' })).toBeInTheDocument();
  });

  it('does not offer a viewer an upload link, but lets them search', async () => {
    mockApi({
      'GET /auth/me/': ok({ user: viewer }),
      'GET /events/facets/': ok(facets),
      'GET /events/': ok(makeEventPage([])),
    });
    renderApp('/events');
    expect(await screen.findByText(/No events have been stored yet/)).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Upload a log' })).not.toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Main' })).toContainElement(
      screen.getByRole('link', { name: 'Events' }),
    );
  });

  it('shows the server explanation for a rejected search, without a pointless retry button', async () => {
    mockApi({
      ...me,
      'GET /events/*': {
        status: 400,
        body: {
          error: {
            code: 'validation_error',
            message: 'x',
            fields: { source_ip: ['Enter an IP address or a network.'] },
          },
        },
      },
    });
    renderApp('/events?source_ip=banana');
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'source ip: Enter an IP address or a network.',
    );
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument();
  });

  it('explains a cancelled slow search', async () => {
    mockApi({
      ...me,
      'GET /events/*': {
        status: 503,
        body: {
          error: {
            code: 'query_timeout',
            message:
              'The search took too long and was cancelled. Narrow the time range or filters.',
          },
        },
      },
    });
    renderApp('/events');
    expect(await screen.findByRole('alert')).toHaveTextContent('took too long');
  });

  it('offers a retry when the server cannot be reached', async () => {
    mockApi({ ...me, 'GET /events/*': new Error('offline') });
    renderApp('/events');
    expect(await screen.findByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('shows log text as inert plain text', async () => {
    const hostile = makeEvent({
      message: '<script>alert(1)</script><img src=x onerror=alert(2)>',
      username: '<b>bold</b>',
    });
    mockApi({ ...me, 'GET /events/*': ok(makeEventPage([hostile])) });
    const { container } = renderApp('/events');
    expect(await screen.findByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();
    expect(container.querySelector('script, img')).toBeNull();
    expect(container.querySelector('main b')).toBeNull();
  });

  it('marks messages that the list had to shorten', async () => {
    mockApi({
      ...me,
      'GET /events/*': ok(
        makeEventPage([makeEvent({ message: 'short start', message_truncated: true })]),
      ),
    });
    renderApp('/events');
    expect(await screen.findByText('short start…')).toBeInTheDocument();
  });
});

describe('event detail', () => {
  const detail = {
    id: 1,
    event_time: '2026-12-04T05:12:01Z',
    ingested_at: '2026-12-04T06:00:00Z',
    source_ip: '203.0.113.5',
    dest_ip: null,
    username: 'root',
    hostname: 'web01',
    category: 'authentication',
    event_type: 'auth.failed_password',
    severity: 'low',
    protocol: 'ssh',
    port: null,
    process: 'sshd',
    pid: 1234,
    message: 'Failed password for root from 203.0.113.5 port 52114 ssh2',
    raw_line:
      'Dec  4 05:12:01 web01 sshd[1234]: Failed password for root from 203.0.113.5 port 52114 ssh2',
    raw_truncated: false,
    attributes: { source_port: 52114, invalid_user: true },
    line_no: 12,
    source_id: 1,
    source_name: 'web01',
    upload: { id: 7, original_filename: 'auth.log' },
  };

  it('shows the raw line first, then parsed fields, details and related searches', async () => {
    mockApi({ ...me, 'GET /events/1/': ok(detail) });
    renderApp('/events/1');
    expect(await screen.findByRole('heading', { level: 1, name: 'Event #1' })).toBeInTheDocument();
    expect(screen.getByText(detail.raw_line, { normalizer: (t) => t })).toBeInTheDocument();
    expect(screen.getByText('sshd[1234]')).toBeInTheDocument();
    expect(screen.getByText('2026-12-04 05:12:01 UTC')).toBeInTheDocument();
    expect(screen.getByText('source_port')).toBeInTheDocument();
    expect(screen.getByText('52114')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'auth.log' })).toHaveAttribute(
      'href',
      '/logs/uploads/7',
    );
    expect(screen.getByRole('link', { name: 'Events from 203.0.113.5' })).toHaveAttribute(
      'href',
      '/events?source_ip=203.0.113.5',
    );
    expect(screen.getByRole('link', { name: 'Events for user root' })).toHaveAttribute(
      'href',
      '/events?username=root',
    );
    expect(screen.getByRole('link', { name: 'Events in the same upload (#7)' })).toHaveAttribute(
      'href',
      '/events?upload=7',
    );
    const window = screen
      .getByRole('link', { name: 'Events within 5 minutes of this one' })
      .getAttribute('href')!;
    const params = new URLSearchParams(window.split('?')[1]);
    expect(params.get('from')).toBe('2026-12-04T05:07:01Z');
    expect(params.get('to')).toBe('2026-12-04T05:17:01Z');
  });

  it('copies the raw line and says so', async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    mockApi({ ...me, 'GET /events/1/': ok(detail) });
    renderApp('/events/1');
    await user.click(await screen.findByRole('button', { name: 'Copy raw line' }));
    expect(writeText).toHaveBeenCalledWith(detail.raw_line);
    expect(await screen.findByText('Copied.')).toBeInTheDocument();
  });

  it('goes back to the exact search it came from', async () => {
    const user = userEvent.setup();
    mockApi({ ...me, 'GET /events/1/': ok(detail), 'GET /events/*': ok(makeEventPage(rows)) });
    renderApp('/events?severity=low&q=pass');
    await user.click((await screen.findAllByRole('link', { name: '2026-12-04 05:12:01 UTC' }))[0]);
    const back = await screen.findByRole('link', { name: 'Back to results' });
    expect(back).toHaveAttribute('href', '/events?severity=low&q=pass');
  });

  it('omits links for fields the event does not have, and flags a cut line', async () => {
    mockApi({
      ...me,
      'GET /events/1/': ok({
        ...detail,
        source_ip: null,
        username: '',
        hostname: '',
        raw_truncated: true,
        attributes: {},
      }),
    });
    renderApp('/events/1');
    await screen.findByRole('heading', { level: 1, name: 'Event #1' });
    expect(screen.queryByRole('link', { name: /^Events from/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^Events for user/ })).not.toBeInTheDocument();
    expect(screen.getByText(/longer than the 8 KiB limit/)).toBeInTheDocument();
    expect(screen.getByText('None recorded for this event.')).toBeInTheDocument();
  });

  it('renders a hostile raw line as text', async () => {
    mockApi({
      ...me,
      'GET /events/1/': ok({
        ...detail,
        raw_line: '<img src=x onerror=alert(1)> \\x1b[31m',
        username: '<script>x</script>',
      }),
    });
    const { container } = renderApp('/events/1');
    await screen.findByRole('heading', { level: 1, name: 'Event #1' });
    expect(container.querySelector('img, script')).toBeNull();
    expect(screen.getAllByText(/<img src=x onerror=alert\(1\)>/).length).toBeGreaterThan(0);
  });

  it('handles an unknown event', async () => {
    mockApi({ ...me, 'GET /events/99/': error(404, 'not_found') });
    renderApp('/events/99');
    expect(await screen.findByRole('heading', { name: 'Event not found' })).toBeInTheDocument();
  });
});

describe('links from other pages', () => {
  it('offers the events of an upload from its status page', async () => {
    mockApi({ ...me, 'GET /uploads/7/': ok(makeUpload({ lines_parsed: 19 })) });
    renderApp('/logs/uploads/7');
    expect(
      await screen.findByRole('link', { name: 'View the events from this upload' }),
    ).toHaveAttribute('href', '/events?upload=7');
  });

  it('does not offer it when nothing was parsed', async () => {
    mockApi({ ...me, 'GET /uploads/7/': ok(makeUpload({ lines_parsed: 0, events_stored: 0 })) });
    renderApp('/logs/uploads/7');
    await screen.findByRole('heading', { level: 1 });
    expect(
      screen.queryByRole('link', { name: 'View the events from this upload' }),
    ).not.toBeInTheDocument();
  });
});
