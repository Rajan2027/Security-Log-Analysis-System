import { Navigate, useLocation } from 'react-router-dom';
import type { ReactNode } from 'react';

import { useAuth } from './AuthContext';

export function RequireAuth({ children }: { children: ReactNode }) {
  const { user, isLoading, isError, retry } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <p role="status" className="status-text">
        Loading…
      </p>
    );
  }
  if (isError) {
    return (
      <section className="status-panel" role="alert">
        <h1>Could not check your session</h1>
        <p>The server could not be reached. Your data is unchanged.</p>
        <button type="button" className="button" onClick={retry}>
          Try again
        </button>
      </section>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return <>{children}</>;
}
