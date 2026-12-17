/** Minimal typed API client. Same-origin only; session cookie + CSRF header (SR-AUTH-03/05). */

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fields?: Record<string, unknown>,
    readonly retryAfterSeconds?: number,
    readonly details?: Record<string, unknown>,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

type UnauthorizedHandler = () => void;
let unauthorizedHandler: UnauthorizedHandler | null = null;

/** Called when a protected request returns 401 (for example the session expired). */
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler;
}

function getCookie(name: string): string | undefined {
  const prefix = `${name}=`;
  return document.cookie
    .split('; ')
    .find((part) => part.startsWith(prefix))
    ?.slice(prefix.length);
}

async function ensureCsrfCookie(): Promise<void> {
  if (!getCookie('csrftoken')) {
    await fetch('/api/v1/auth/csrf/', { credentials: 'same-origin' });
  }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE';
  body?: unknown;
  /** Skip the global "session expired" handling (used by sign-in and the initial session check). */
  ignoreUnauthorized?: boolean;
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? 'GET';
  const unsafe = method !== 'GET';
  let response: Response;
  try {
    if (unsafe) await ensureCsrfCookie();
    const headers: Record<string, string> = { Accept: 'application/json' };
    const isForm = typeof FormData !== 'undefined' && options.body instanceof FormData;
    // For FormData the browser must set the multipart boundary itself.
    if (options.body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
    if (unsafe) headers['X-CSRFToken'] = getCookie('csrftoken') ?? '';
    response = await fetch(`/api/v1${path}`, {
      method,
      credentials: 'same-origin',
      headers,
      body:
        options.body === undefined
          ? undefined
          : isForm
            ? (options.body as FormData)
            : JSON.stringify(options.body),
    });
  } catch {
    throw new ApiError(0, 'network_error', 'Could not reach the server.');
  }

  if (response.status === 204) return undefined as T;
  const data: unknown = await response.json().catch(() => null);
  if (response.ok) return data as T;

  const error = (
    data as {
      error?: {
        code?: string;
        message?: string;
        fields?: Record<string, unknown>;
        details?: Record<string, unknown>;
      };
    } | null
  )?.error;
  if (response.status === 401 && !options.ignoreUnauthorized) unauthorizedHandler?.();
  // Replies produced by the web server itself (not by the API) are HTML, not JSON.
  if (!error && response.status === 413) {
    throw new ApiError(413, 'file_too_large', 'The file is too large to upload.');
  }
  if (!error && [502, 503, 504].includes(response.status)) {
    throw new ApiError(
      response.status,
      'server_unavailable',
      'The server is not available right now. Please try again shortly.',
    );
  }
  const retryAfter = Number(response.headers.get('Retry-After'));
  throw new ApiError(
    response.status,
    error?.code ?? 'error',
    error?.message ?? 'The request failed.',
    error?.fields,
    Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter : undefined,
    error?.details,
  );
}
