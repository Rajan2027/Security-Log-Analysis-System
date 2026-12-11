import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { Navigate, useLocation } from 'react-router-dom';

import { ApiError } from '../api/client';
import { useAuth } from '../auth/AuthContext';

function messageFor(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Something went wrong. Please try again.';
  if (error.code === 'network_error') {
    return 'Could not reach the server. Check your connection and try again.';
  }
  if (error.code === 'invalid_credentials') return 'The username or password is incorrect.';
  if (error.code === 'locked') {
    const minutes = Math.max(1, Math.ceil((error.retryAfterSeconds ?? 60) / 60));
    return `Too many failed sign-in attempts. Please try again in about ${minutes} minute${minutes === 1 ? '' : 's'}.`;
  }
  if (error.code === 'rate_limited')
    return 'Too many requests. Please wait a moment and try again.';
  if (error.code === 'validation_error') return 'Enter your username and password.';
  return 'Sign-in failed. Please try again.';
}

export default function LoginPage() {
  const { user, login, sessionExpired } = useAuth();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? '/';
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const errorRef = useRef<HTMLDivElement>(null);

  // Move focus to the error so screen-reader users hear it (runs after the message renders).
  useEffect(() => {
    if (error) errorRef.current?.focus();
  }, [error]);

  if (user) return <Navigate to={from} replace />;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      await login(username, password);
      // Signed-in state now drives the redirect (<Navigate> above): a single navigation.
    } catch (caught) {
      setPassword('');
      setError(messageFor(caught));
      setPending(false);
    }
  }

  return (
    <section className="auth-panel" aria-labelledby="signin-heading">
      <h1 id="signin-heading">Sign in</h1>
      {sessionExpired && !error && (
        <p role="status" className="notice">
          Your session ended. Please sign in again.
        </p>
      )}
      {error && (
        <div ref={errorRef} role="alert" tabIndex={-1} className="form-error">
          <strong>Error:</strong> {error}
        </div>
      )}
      <form onSubmit={onSubmit} noValidate>
        <div className="field">
          <label htmlFor="username">Username</label>
          <input
            id="username"
            name="username"
            type="text"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="password">Password</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>
        <button type="submit" className="button" disabled={pending}>
          {pending ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </section>
  );
}
