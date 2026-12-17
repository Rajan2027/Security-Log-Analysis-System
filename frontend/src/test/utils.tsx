import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';

import App from '../App';
import type { ApiUser } from '../auth/types';

export interface MockCall {
  method: string;
  path: string;
  body: unknown;
  headers: Record<string, string>;
}

export interface MockResponse {
  status: number;
  body?: unknown;
  headers?: Record<string, string>;
}

type Handler = (call: MockCall) => MockResponse | Error | Promise<MockResponse | Error>;

/** Replace global fetch with a handler keyed by "METHOD /path" (path after /api/v1). */
export function mockApi(routes: Record<string, Handler | MockResponse | Error>) {
  const calls: MockCall[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input).replace(/^\/api\/v1/, '');
    const method = init?.method ?? 'GET';
    const call: MockCall = {
      method,
      path: url,
      body:
        init?.body instanceof FormData
          ? Object.fromEntries(init.body.entries())
          : init?.body
            ? JSON.parse(String(init.body))
            : undefined,
      headers: (init?.headers ?? {}) as Record<string, string>,
    };
    calls.push(call);
    const key = `${method} ${url}`;
    // An entry ending in "*" matches any query string: "GET /events/*" matches "/events/?q=x".
    const route =
      routes[key] ??
      Object.entries(routes).find(([k]) => k.endsWith('*') && key.startsWith(k.slice(0, -1)))?.[1];
    if (!route) throw new Error(`Unmocked request: ${method} ${url}`);
    const result = typeof route === 'function' ? await route(call) : route;
    if (result instanceof Error) throw result;
    return new Response(result.status === 204 ? null : JSON.stringify(result.body ?? {}), {
      status: result.status,
      headers: result.headers,
    });
  });
  vi.stubGlobal('fetch', fetchMock);
  return { calls, fetchMock };
}

export const analyst: ApiUser = {
  id: 1,
  username: 'asha',
  email: 'asha@example.org',
  role: 'analyst',
};
export const ok = (body: unknown): MockResponse => ({ status: 200, body });
export const error = (
  status: number,
  code: string,
  headers?: Record<string, string>,
): MockResponse => ({
  status,
  body: { error: { code, message: code } },
  headers,
});

export const viewer: ApiUser = {
  id: 2,
  username: 'dr.rao',
  email: 'rao@example.org',
  role: 'viewer',
};

export function makeUpload(overrides: Record<string, unknown> = {}) {
  return {
    id: 7,
    original_filename: 'auth.log',
    source_name: 'web01',
    log_type: 'auth_log',
    timezone: 'UTC',
    assumed_year: 2026,
    status: 'done',
    size_bytes: 2048,
    sha256: 'a'.repeat(64),
    lines_read: 19,
    lines_blank: 0,
    lines_parsed: 19,
    events_stored: 19,
    duplicates_skipped: 0,
    lines_failed: 0,
    failures_capped: false,
    year_rollovers: 0,
    alerts_created: 0,
    error_message: '',
    uploaded_by: 'asha',
    created_at: '2026-12-04T05:12:01.123456Z',
    started_at: '2026-12-04T05:12:02Z',
    finished_at: '2026-12-04T05:12:03Z',
    warnings: [],
    ...overrides,
  };
}

export function makeEvent(overrides: Record<string, unknown> = {}) {
  return {
    id: 1,
    event_time: '2026-12-04T05:12:01Z',
    source_ip: '203.0.113.5',
    username: 'root',
    hostname: 'web01',
    event_type: 'auth.failed_password',
    category: 'authentication',
    severity: 'low',
    process: 'sshd',
    message: 'Failed password for root from 203.0.113.5 port 52114 ssh2',
    message_truncated: false,
    source_name: 'web01',
    upload_id: 7,
    line_no: 12,
    ...overrides,
  };
}

export function makeEventPage(rows: unknown[], overrides: Record<string, unknown> = {}) {
  return {
    count: rows.length,
    page: 1,
    page_size: 50,
    window_limit: 10000,
    results: rows,
    ...overrides,
  };
}

export const facets = {
  severities: [
    { value: 'info', label: 'Informational' },
    { value: 'low', label: 'Low' },
    { value: 'medium', label: 'Medium' },
    { value: 'high', label: 'High' },
    { value: 'critical', label: 'Critical' },
  ],
  event_types: [
    { value: 'auth.failed_password', category: 'authentication', severity: 'low' },
    { value: 'auth.login_success', category: 'authentication', severity: 'info' },
  ],
  sources: [
    { id: 1, name: 'web01' },
    { id: 2, name: 'db01' },
  ],
};

export function renderApp(path = '/') {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const utils = render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return { ...utils, queryClient };
}
