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
      body: init?.body ? JSON.parse(String(init.body)) : undefined,
      headers: (init?.headers ?? {}) as Record<string, string>,
    };
    calls.push(call);
    const route = routes[`${method} ${url}`];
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
