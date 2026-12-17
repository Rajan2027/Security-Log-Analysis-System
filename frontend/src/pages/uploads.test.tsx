import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { analyst, error, makeUpload, mockApi, ok, renderApp, viewer } from '../test/utils';

vi.mock('../config', () => ({ POLL_INTERVAL_MS: 15, MAX_UPLOAD_BYTES: 10 * 1024 * 1024 }));

beforeEach(() => {
  document.cookie = 'csrftoken=test-token-123';
});
afterEach(() => {
  vi.unstubAllGlobals();
  document.cookie = 'csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT';
});

const me = { 'GET /auth/me/': ok({ user: analyst }) };
const logFile = (name = 'auth.log', size = 40) =>
  new File(['Dec  4 05:12:01 web01 sshd[1]: hello\n'.repeat(Math.ceil(size / 38))], name, {
    type: 'text/plain',
  });

async function fillValid(user: ReturnType<typeof userEvent.setup>, file = logFile()) {
  await user.upload(await screen.findByLabelText('Log file'), file);
  await user.type(screen.getByLabelText('Log source name'), 'web01');
}

describe('navigation and roles', () => {
  it('shows upload and history links to an analyst', async () => {
    mockApi({ ...me });
    renderApp('/');
    const nav = await screen.findByRole('navigation', { name: 'Main' });
    expect(within(nav).getByRole('link', { name: 'Upload log' })).toBeInTheDocument();
    expect(within(nav).getByRole('link', { name: 'Upload history' })).toBeInTheDocument();
  });

  it('hides the upload link from a viewer and explains if they open the page directly', async () => {
    mockApi({ 'GET /auth/me/': ok({ user: viewer }) });
    renderApp('/logs/upload');
    expect(await screen.findByRole('alert')).toHaveTextContent('read-only');
    expect(screen.queryByLabelText('Log file')).not.toBeInTheDocument();
    expect(
      within(screen.getByRole('navigation', { name: 'Main' })).queryByRole('link', {
        name: 'Upload log',
      }),
    ).not.toBeInTheDocument();
  });
});

describe('upload form', () => {
  it('has labelled fields with helpful hints and safe defaults', async () => {
    mockApi({ ...me });
    renderApp('/logs/upload');
    expect(await screen.findByLabelText('Log file')).toHaveAttribute(
      'accept',
      '.log,.txt,text/plain',
    );
    expect(screen.getByLabelText('Time zone of the log')).toHaveValue('UTC');
    expect(screen.getByLabelText('Year of the log')).toHaveValue(new Date().getFullYear());
    expect(screen.getByLabelText('Log type')).toBeInTheDocument();
    expect(screen.getByText(/most servers use UTC/)).toBeInTheDocument();
  });

  it('validates before sending anything', async () => {
    const user = userEvent.setup();
    const { fetchMock } = mockApi({ ...me });
    renderApp('/logs/upload');
    await user.click(await screen.findByRole('button', { name: 'Upload and analyse' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Please correct the highlighted fields.',
    );
    expect(screen.getByLabelText('Log file')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByText('Choose a log file.')).toBeInTheDocument();
    expect(screen.getByText('Enter a name for this log source.')).toBeInTheDocument();
    expect(fetchMock.mock.calls.filter(([, init]) => init?.method === 'POST')).toHaveLength(0);
  });

  it.each([
    ['evil.exe', 40, 'Only .log and .txt files'],
    ['auth.log', 11 * 1024 * 1024, 'the limit is 10.0 MB'],
  ])('refuses %s (%i bytes) on the client as a convenience', async (name, size, message) => {
    const user = userEvent.setup({ applyAccept: false });
    mockApi({ ...me });
    renderApp('/logs/upload');
    const file = logFile(name);
    Object.defineProperty(file, 'size', { value: size });
    await user.upload(await screen.findByLabelText('Log file', { selector: 'input' }), file);
    await user.type(screen.getByLabelText('Log source name'), 'web01');
    await user.click(screen.getByRole('button', { name: 'Upload and analyse' }));
    expect(await screen.findByText(new RegExp(message))).toBeInTheDocument();
  });

  it('rejects an unknown time zone and a silly year', async () => {
    const user = userEvent.setup();
    mockApi({ ...me });
    renderApp('/logs/upload');
    await fillValid(user);
    await user.clear(screen.getByLabelText('Time zone of the log'));
    await user.type(screen.getByLabelText('Time zone of the log'), 'Mars/Phobos');
    await user.clear(screen.getByLabelText('Year of the log'));
    await user.type(screen.getByLabelText('Year of the log'), '1850');
    await user.click(screen.getByRole('button', { name: 'Upload and analyse' }));
    expect(await screen.findByText(/Choose a valid time zone/)).toBeInTheDocument();
    expect(screen.getByText('Enter a four-digit year.')).toBeInTheDocument();
  });

  it('sends the file and settings as multipart with the CSRF header, then shows the upload', async () => {
    const user = userEvent.setup();
    const queued = makeUpload({ id: 7, status: 'queued' });
    const { calls } = mockApi({
      ...me,
      'POST /uploads/': { status: 202, body: queued },
      'GET /uploads/7/': ok(queued),
    });
    renderApp('/logs/upload');
    await fillValid(user);
    await user.click(screen.getByRole('button', { name: 'Upload and analyse' }));
    expect(await screen.findByRole('heading', { level: 1, name: /Upload #7/ })).toBeInTheDocument();
    const post = calls.find((c) => c.method === 'POST')!;
    const body = post.body as Record<string, FormDataEntryValue>;
    expect(body).toMatchObject({
      log_type: 'auth_log',
      source_name: 'web01',
      timezone: 'UTC',
      assumed_year: String(new Date().getFullYear()),
    });
    expect((body.file as File).name).toBe('auth.log');
    expect(post.headers['X-CSRFToken']).toBe('test-token-123');
    expect(post.headers['Content-Type']).toBeUndefined(); // the browser sets the multipart boundary
  });

  it('links to the existing upload when the file was already uploaded', async () => {
    const user = userEvent.setup();
    mockApi({
      ...me,
      'POST /uploads/': {
        status: 409,
        body: {
          error: {
            code: 'duplicate_upload',
            message: 'This exact file was already uploaded for this log source.',
            details: { existing_upload_id: 3 },
          },
        },
      },
    });
    renderApp('/logs/upload');
    await fillValid(user);
    await user.click(screen.getByRole('button', { name: 'Upload and analyse' }));
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('already uploaded');
    expect(within(alert).getByRole('link', { name: 'View the existing upload' })).toHaveAttribute(
      'href',
      '/logs/uploads/3',
    );
  });

  it.each([
    [413, 'file_too_large', 'The file is larger than the 10 MB limit.'],
    [415, 'archive_not_supported', 'This looks like ZIP archives, which are not accepted.'],
  ])('shows the server message for %i', async (status, code, message) => {
    const user = userEvent.setup();
    mockApi({ ...me, 'POST /uploads/': { status, body: { error: { code, message } } } });
    renderApp('/logs/upload');
    await fillValid(user);
    await user.click(screen.getByRole('button', { name: 'Upload and analyse' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(message);
    expect(screen.getByRole('button', { name: 'Upload and analyse' })).toBeEnabled();
  });

  it('places server-side field errors on the right field', async () => {
    const user = userEvent.setup();
    mockApi({
      ...me,
      'POST /uploads/': {
        status: 400,
        body: {
          error: {
            code: 'validation_error',
            message: 'x',
            fields: { timezone: ['Choose a valid IANA time zone.'] },
          },
        },
      },
    });
    renderApp('/logs/upload');
    await fillValid(user);
    await user.click(screen.getByRole('button', { name: 'Upload and analyse' }));
    expect(await screen.findByText('Choose a valid IANA time zone.')).toBeInTheDocument();
    expect(screen.getByLabelText('Time zone of the log')).toHaveAttribute('aria-invalid', 'true');
  });

  it('reports a network failure and keeps the form usable', async () => {
    const user = userEvent.setup();
    mockApi({ ...me, 'POST /uploads/': new Error('offline') });
    renderApp('/logs/upload');
    await fillValid(user);
    await user.click(screen.getByRole('button', { name: 'Upload and analyse' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server');
    expect(screen.getByLabelText('Log source name')).toHaveValue('web01');
  });
});

describe('upload status page', () => {
  it('polls while the worker is busy, then shows the summary and stops polling', async () => {
    let calls = 0;
    const sequence = [
      makeUpload({ status: 'queued' }),
      makeUpload({ status: 'running' }),
      makeUpload({ status: 'done' }),
    ];
    mockApi({
      ...me,
      'GET /uploads/7/': () => ok(sequence[Math.min(calls++, sequence.length - 1)]),
    });
    renderApp('/logs/uploads/7');
    expect(await screen.findByText(/Waiting for the background worker/)).toBeInTheDocument();
    expect(await screen.findByText('Processing the file…')).toBeInTheDocument();
    expect(await screen.findByText('Processing finished.')).toBeInTheDocument();
    const table = screen.getByRole('table', { name: 'What happened to each line' });
    expect(within(table).getByRole('row', { name: /Lines read\s*19/ })).toBeInTheDocument();
    expect(within(table).getByRole('row', { name: /Duplicates skipped\s*0/ })).toBeInTheDocument();
    const settled = calls;
    await new Promise((resolve) => setTimeout(resolve, 120));
    expect(calls).toBe(settled); // polling stopped once the status was final
  });

  it('shows warnings and a link to the failed lines', async () => {
    mockApi({
      ...me,
      'GET /uploads/7/': ok(
        makeUpload({
          lines_failed: 8,
          lines_parsed: 1,
          warnings: ['More than half of the lines could not be parsed.'],
        }),
      ),
    });
    renderApp('/logs/uploads/7');
    expect(await screen.findByText(/More than half of the lines/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'View the 8 failed lines' })).toHaveAttribute(
      'href',
      '/logs/uploads/7/failures',
    );
  });

  it('shows a failed upload clearly', async () => {
    mockApi({
      ...me,
      'GET /uploads/7/': ok(
        makeUpload({ status: 'failed', error_message: 'Processing failed (RuntimeError).' }),
      ),
    });
    renderApp('/logs/uploads/7');
    expect(await screen.findByRole('alert')).toHaveTextContent('Processing failed (RuntimeError).');
    expect(
      screen.queryByRole('table', { name: 'What happened to each line' }),
    ).not.toBeInTheDocument();
  });

  it('shows file names as inert text, never as markup', async () => {
    const hostile = '<img src=x onerror=alert(1)>.log';
    mockApi({ ...me, 'GET /uploads/7/': ok(makeUpload({ original_filename: hostile })) });
    const { container } = renderApp('/logs/uploads/7');
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(hostile);
    expect(container.querySelector('img')).toBeNull();
  });

  it('handles an unknown upload', async () => {
    mockApi({ ...me, 'GET /uploads/99/': error(404, 'not_found') });
    renderApp('/logs/uploads/99');
    expect(await screen.findByRole('heading', { name: 'Upload not found' })).toBeInTheDocument();
  });

  it('offers a retry when the server cannot be reached', async () => {
    mockApi({ ...me, 'GET /uploads/7/': new Error('offline') });
    renderApp('/logs/uploads/7');
    expect(
      await screen.findByRole('button', { name: 'Try again' }, { timeout: 4000 }),
    ).toBeInTheDocument();
  });
});

describe('upload history', () => {
  it('shows an empty state with a call to action', async () => {
    mockApi({
      ...me,
      'GET /uploads/?page=1': ok({ count: 0, page: 1, page_size: 50, results: [] }),
    });
    renderApp('/logs/uploads');
    expect(await screen.findByText(/No logs have been uploaded yet/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Upload your first log' })).toBeInTheDocument();
  });

  it('lists uploads in an accessible table and pages through them', async () => {
    const rows = [
      makeUpload({ id: 2, original_filename: 'b.log' }),
      makeUpload({ id: 1, original_filename: 'a.log', status: 'queued' }),
    ];
    mockApi({
      ...me,
      'GET /uploads/?page=1': ok({ count: 120, page: 1, page_size: 50, results: rows }),
      'GET /uploads/?page=2': ok({
        count: 120,
        page: 2,
        page_size: 50,
        results: [makeUpload({ id: 0, original_filename: 'old.log' })],
      }),
    });
    const user = userEvent.setup();
    renderApp('/logs/uploads');
    const table = await screen.findByRole('table', { name: 'Uploaded log files, newest first' });
    expect(within(table).getByRole('link', { name: 'b.log' })).toHaveAttribute(
      'href',
      '/logs/uploads/2',
    );
    expect(within(table).getByText('Queued')).toBeInTheDocument();
    expect(screen.getByText('Page 1 of 3')).toBeInTheDocument();
    expect(screen.getByText('Previous')).toHaveAttribute('aria-disabled', 'true');
    await user.click(screen.getByRole('link', { name: 'Next' }));
    expect(await screen.findByRole('link', { name: 'old.log' })).toBeInTheDocument();
    expect(screen.getByText('Page 2 of 3')).toBeInTheDocument();
  });

  it('does not offer a viewer an upload link in the empty state', async () => {
    mockApi({
      'GET /auth/me/': ok({ user: viewer }),
      'GET /uploads/?page=1': ok({ count: 0, page: 1, page_size: 50, results: [] }),
    });
    renderApp('/logs/uploads');
    expect(await screen.findByText(/No logs have been uploaded yet/)).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Upload your first log' })).not.toBeInTheDocument();
  });
});

describe('failed lines', () => {
  it('shows reasons and renders log text as plain text only', async () => {
    const hostile = 'Dec  4 <script>alert(1)</script> not a log line';
    mockApi({
      ...me,
      'GET /uploads/7/failures/?page=1': ok({
        count: 2,
        page: 1,
        page_size: 50,
        results: [
          { id: 1, line_no: 3, reason: 'invalid_timestamp', raw_line: hostile },
          { id: 2, line_no: 9, reason: 'unrecognized_envelope', raw_line: 'garbage' },
        ],
      }),
    });
    const { container } = renderApp('/logs/uploads/7/failures');
    expect(
      await screen.findByRole('heading', { name: 'Failed lines for upload #7' }),
    ).toBeInTheDocument();
    // Identity normalizer: keep the double space so the text is compared exactly as sent.
    expect(screen.getByText(hostile, { normalizer: (text) => text })).toBeInTheDocument();
    expect(container.querySelector('script')).toBeNull();
    expect(screen.getByText(/Invalid date or time/)).toBeInTheDocument();
    expect(screen.getByText(/Not a recognised log line/)).toBeInTheDocument();
  });

  it('says so when nothing failed', async () => {
    mockApi({
      ...me,
      'GET /uploads/7/failures/?page=1': ok({ count: 0, page: 1, page_size: 50, results: [] }),
    });
    renderApp('/logs/uploads/7/failures');
    expect(await screen.findByText('No lines failed.')).toBeInTheDocument();
  });
});

describe('session handling on the new pages', () => {
  it('sends an anonymous visitor to sign-in and back again', async () => {
    mockApi({ 'GET /auth/me/': error(401, 'not_authenticated') });
    renderApp('/logs/uploads');
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByRole('navigation', { name: 'Main' })).not.toBeInTheDocument(),
    );
  });
});
