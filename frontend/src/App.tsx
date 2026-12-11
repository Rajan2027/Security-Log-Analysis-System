import { useState } from 'react';
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom';

import { AuthProvider, useAuth } from './auth/AuthContext';
import { RequireAuth } from './auth/RequireAuth';
import { ROLE_LABELS } from './auth/types';
import LoginPage from './pages/LoginPage';

function FoundationPage() {
  return (
    <>
      <h1>Security Log Analysis System</h1>
      <section className="status-panel" aria-labelledby="status-heading">
        <h2 id="status-heading">Foundation build (milestone M1)</h2>
        <p>
          Sign-in, roles and the audit log are in place. No log ingestion, detection or alerting
          exists yet, and no security data is shown.
        </p>
      </section>
    </>
  );
}

function NotFoundPage() {
  return (
    <>
      <h1>Page not found</h1>
      <p>
        <a href="/">Return to the start page</a>
      </p>
    </>
  );
}

function Header() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState(false);

  async function onSignOut() {
    setError(false);
    try {
      await logout();
      navigate('/login', { replace: true });
    } catch {
      setError(true);
    }
  }

  return (
    <header className="app-header">
      <span className="app-name">Security Log Analysis System</span>
      {user && (
        <div className="session-info">
          <span>
            Signed in as <strong>{user.username}</strong> ({ROLE_LABELS[user.role]})
          </span>
          <button type="button" className="button button-secondary" onClick={onSignOut}>
            Sign out
          </button>
          {error && (
            <span role="alert" className="inline-error">
              Could not sign out. Try again.
            </span>
          )}
        </div>
      )}
    </header>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <Header />
      <main id="main" className="app-main">
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <RequireAuth>
                <FoundationPage />
              </RequireAuth>
            }
          />
          <Route path="/index.html" element={<Navigate to="/" replace />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
    </AuthProvider>
  );
}
