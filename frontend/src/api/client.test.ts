import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { api, ApiError, setUnauthorizedHandler } from './client';

function respond(status: number, body?: unknown, headers?: Record<string, string>) {
  return new Response(status === 204 ? null : JSON.stringify(body ?? {}), { status, headers });
}

beforeEach(() => {
  document.cookie = 'csrftoken=abc123';
});
afterEach(() => {
  vi.unstubAllGlobals();
  setUnauthorizedHandler(null);
  document.cookie = 'csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT';
});

describe('api client', () => {
  it('does not send a CSRF header on GET requests', async () => {
    const fetchMock = vi.fn<typeof fetch>(async () => respond(200, { a: 1 }));
    vi.stubGlobal('fetch', fetchMock);
    await api('/things/');
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>)['X-CSRFToken']).toBeUndefined();
    expect(init.credentials).toBe('same-origin');
  });

  it('sends the CSRF token on unsafe requests', async () => {
    const fetchMock = vi.fn<typeof fetch>(async () => respond(200, {}));
    vi.stubGlobal('fetch', fetchMock);
    await api('/things/', { method: 'POST', body: { x: 1 } });
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>)['X-CSRFToken']).toBe('abc123');
    expect(init.body).toBe('{"x":1}');
  });

  it('fetches a CSRF cookie first when none exists', async () => {
    document.cookie = 'csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT';
    const fetchMock = vi.fn<typeof fetch>(async (url) => {
      if (String(url).endsWith('/auth/csrf/')) document.cookie = 'csrftoken=fresh';
      return respond(200, {});
    });
    vi.stubGlobal('fetch', fetchMock);
    await api('/things/', { method: 'POST', body: {} });
    expect(String(fetchMock.mock.calls[0][0])).toBe('/api/v1/auth/csrf/');
    const init = fetchMock.mock.calls[1][1] as RequestInit;
    expect((init.headers as Record<string, string>)['X-CSRFToken']).toBe('fresh');
  });

  it('returns undefined for 204 responses', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => respond(204)),
    );
    await expect(api('/x/', { method: 'POST' })).resolves.toBeUndefined();
  });

  it('maps API errors, including Retry-After', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        respond(429, { error: { code: 'locked', message: 'm' } }, { 'Retry-After': '30' }),
      ),
    );
    await expect(api('/x/')).rejects.toMatchObject({
      status: 429,
      code: 'locked',
      retryAfterSeconds: 30,
    });
  });

  it('turns network failures into ApiError(network_error)', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => Promise.reject(new TypeError('down'))),
    );
    await expect(api('/x/')).rejects.toBeInstanceOf(ApiError);
    await expect(api('/x/')).rejects.toMatchObject({ code: 'network_error', status: 0 });
  });

  it('notifies the unauthorized handler on 401 unless told to ignore it', async () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => respond(401, { error: { code: 'not_authenticated' } })),
    );
    await expect(api('/x/')).rejects.toBeInstanceOf(ApiError);
    expect(handler).toHaveBeenCalledTimes(1);
    await expect(api('/x/', { ignoreUnauthorized: true })).rejects.toBeInstanceOf(ApiError);
    expect(handler).toHaveBeenCalledTimes(1);
  });

  it('gives web-server error pages (no JSON body) a clear code and message', async () => {
    const html = (status: number) =>
      new Response('<html><body>nginx error</body></html>', {
        status,
        headers: { 'Content-Type': 'text/html' },
      });
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => html(413)),
    );
    await expect(api('/x/')).rejects.toMatchObject({ status: 413, code: 'file_too_large' });
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => html(502)),
    );
    await expect(api('/x/')).rejects.toMatchObject({ status: 502, code: 'server_unavailable' });
  });

  it('keeps the API message for a 413 when the body is JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        respond(413, {
          error: { code: 'file_too_large', message: 'The file is larger than the 10 MB limit.' },
        }),
      ),
    );
    await expect(api('/x/')).rejects.toMatchObject({
      message: 'The file is larger than the 10 MB limit.',
    });
  });
});
