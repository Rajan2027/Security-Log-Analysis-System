import { act, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { analyst, error, mockApi, ok, renderApp } from '../test/utils';

const anonymous = error(401, 'not_authenticated');

beforeEach(() => {
  document.cookie = 'csrftoken=test-token-123';
});
afterEach(() => {
  vi.unstubAllGlobals();
  document.cookie = 'csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT';
});

async function fillAndSubmit(
  user: ReturnType<typeof userEvent.setup>,
  name = 'asha',
  pw = 'pw-123',
) {
  await user.type(await screen.findByLabelText('Username'), name);
  await user.type(screen.getByLabelText('Password'), pw);
  await user.click(screen.getByRole('button', { name: 'Sign in' }));
}

describe('route protection', () => {
  it('redirects anonymous visitors to the sign-in page', async () => {
    mockApi({ 'GET /auth/me/': anonymous });
    renderApp('/');
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    expect(screen.queryByText(/Foundation build/)).not.toBeInTheDocument();
  });

  it('sends an already signed-in user away from the sign-in page', async () => {
    mockApi({ 'GET /auth/me/': ok({ user: analyst }) });
    renderApp('/login');
    expect(await screen.findByText(/Foundation build/)).toBeInTheDocument();
  });

  it('shows a retryable error (not a sign-in form) when the server cannot be reached', async () => {
    mockApi({ 'GET /auth/me/': new Error('offline') });
    renderApp('/');
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not check your session');
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });
});

describe('sign-in', () => {
  it('signs in, sends the CSRF header, and shows who is signed in', async () => {
    const user = userEvent.setup();
    const { calls } = mockApi({
      'GET /auth/me/': anonymous,
      'POST /auth/login/': ok({ user: analyst }),
    });
    renderApp('/');
    await fillAndSubmit(user);
    expect(await screen.findByText(/Foundation build/)).toBeInTheDocument();
    expect(screen.getByText(/Signed in as/)).toHaveTextContent('asha');
    expect(screen.getByText(/Signed in as/)).toHaveTextContent('Analyst');
    const login = calls.find((c) => c.method === 'POST' && c.path === '/auth/login/');
    expect(login?.body).toEqual({ username: 'asha', password: 'pw-123' });
    expect(login?.headers['X-CSRFToken']).toBe('test-token-123');
  });

  it('returns to the page the user originally asked for', async () => {
    const user = userEvent.setup();
    mockApi({ 'GET /auth/me/': anonymous, 'POST /auth/login/': ok({ user: analyst }) });
    renderApp('/?tab=1');
    await fillAndSubmit(user);
    expect(await screen.findByText(/Foundation build/)).toBeInTheDocument();
  });

  it('shows one generic message for wrong credentials and clears the password', async () => {
    const user = userEvent.setup();
    mockApi({ 'GET /auth/me/': anonymous, 'POST /auth/login/': error(401, 'invalid_credentials') });
    renderApp('/');
    await fillAndSubmit(user);
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('The username or password is incorrect.');
    expect(screen.getByLabelText('Password')).toHaveValue('');
    expect(screen.getByLabelText('Username')).toHaveValue('asha');
    expect(alert).toHaveFocus();
  });

  it('explains a lockout and how long to wait', async () => {
    const user = userEvent.setup();
    mockApi({
      'GET /auth/me/': anonymous,
      'POST /auth/login/': error(429, 'locked', { 'Retry-After': '900' }),
    });
    renderApp('/');
    await fillAndSubmit(user);
    expect(await screen.findByRole('alert')).toHaveTextContent('about 15 minutes');
  });

  it('explains rate limiting', async () => {
    const user = userEvent.setup();
    mockApi({ 'GET /auth/me/': anonymous, 'POST /auth/login/': error(429, 'rate_limited') });
    renderApp('/');
    await fillAndSubmit(user);
    expect(await screen.findByRole('alert')).toHaveTextContent('Too many requests');
  });

  it('reports network failures clearly', async () => {
    const user = userEvent.setup();
    mockApi({ 'GET /auth/me/': anonymous, 'POST /auth/login/': new Error('offline') });
    renderApp('/');
    await fillAndSubmit(user);
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server');
  });

  it('disables the button while a request is in flight', async () => {
    const user = userEvent.setup();
    let release: (value: ReturnType<typeof ok>) => void = () => {};
    mockApi({
      'GET /auth/me/': anonymous,
      'POST /auth/login/': () => new Promise((resolve) => (release = resolve)),
    });
    renderApp('/');
    await fillAndSubmit(user);
    expect(await screen.findByRole('button', { name: 'Signing in…' })).toBeDisabled();
    await act(async () => release(ok({ user: analyst })));
  });

  it('labels both fields and uses the right autocomplete hints', async () => {
    mockApi({ 'GET /auth/me/': anonymous });
    renderApp('/');
    expect(await screen.findByLabelText('Username')).toHaveAttribute('autocomplete', 'username');
    expect(screen.getByLabelText('Password')).toHaveAttribute('autocomplete', 'current-password');
    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password');
  });
});

describe('sign-out and session expiry', () => {
  it('signs out, calls the API with CSRF, and returns to the sign-in page', async () => {
    const user = userEvent.setup();
    const { calls } = mockApi({
      'GET /auth/me/': ok({ user: analyst }),
      'POST /auth/logout/': { status: 204 },
    });
    renderApp('/');
    await user.click(await screen.findByRole('button', { name: 'Sign out' }));
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    const logout = calls.find((c) => c.path === '/auth/logout/');
    expect(logout?.headers['X-CSRFToken']).toBe('test-token-123');
    expect(screen.queryByText(/Signed in as/)).not.toBeInTheDocument();
  });

  it('discards cached data belonging to the previous user when signing out', async () => {
    const user = userEvent.setup();
    mockApi({
      'GET /auth/me/': ok({ user: analyst }),
      'POST /auth/logout/': { status: 204 },
    });
    const { queryClient } = renderApp('/');
    await screen.findByText(/Foundation build/);
    queryClient.setQueryData(['alerts'], [{ id: 1, title: 'previous user data' }]);
    await user.click(screen.getByRole('button', { name: 'Sign out' }));
    await screen.findByRole('heading', { name: 'Sign in' });
    expect(queryClient.getQueryData(['alerts'])).toBeUndefined();
  });

  it('keeps the user signed in and says so if sign-out fails', async () => {
    const user = userEvent.setup();
    mockApi({
      'GET /auth/me/': ok({ user: analyst }),
      'POST /auth/logout/': error(500, 'error'),
    });
    renderApp('/');
    await user.click(await screen.findByRole('button', { name: 'Sign out' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not sign out');
    expect(screen.getByText(/Signed in as/)).toBeInTheDocument();
  });

  it('tells the user when their session ended and returns them to sign-in', async () => {
    let signedIn = true;
    mockApi({
      'GET /auth/me/': () => (signedIn ? ok({ user: analyst }) : anonymous),
    });
    const { queryClient } = renderApp('/');
    await screen.findByText(/Foundation build/);
    signedIn = false;
    await act(async () => {
      await queryClient.refetchQueries({ queryKey: ['me'] });
    });
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument(),
    );
    expect(screen.queryByText(/Signed in as/)).not.toBeInTheDocument();
  });
});
