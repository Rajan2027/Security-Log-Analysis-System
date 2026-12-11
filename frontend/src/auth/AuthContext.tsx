import { useQuery, useQueryClient } from '@tanstack/react-query';
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';

import { api, ApiError, setUnauthorizedHandler } from '../api/client';
import type { ApiUser } from './types';

const ME_KEY = ['me'] as const;

async function fetchMe(): Promise<ApiUser | null> {
  try {
    const result = await api<{ user: ApiUser }>('/auth/me/', { ignoreUnauthorized: true });
    return result.user;
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

interface AuthState {
  user: ApiUser | null;
  isLoading: boolean;
  isError: boolean;
  /** True after a signed-in session ended without the user signing out. */
  sessionExpired: boolean;
  retry: () => void;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const me = useQuery({
    queryKey: ME_KEY,
    queryFn: fetchMe,
    retry: false,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  });
  const [sessionExpired, setSessionExpired] = useState(false);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (queryClient.getQueryData(ME_KEY)) {
        setSessionExpired(true);
        queryClient.setQueryData(ME_KEY, null);
      }
    });
    return () => setUnauthorizedHandler(null);
  }, [queryClient]);

  const login = useCallback(
    async (username: string, password: string) => {
      const result = await api<{ user: ApiUser }>('/auth/login/', {
        method: 'POST',
        body: { username, password },
        ignoreUnauthorized: true,
      });
      setSessionExpired(false);
      queryClient.setQueryData(ME_KEY, result.user);
    },
    [queryClient],
  );

  const logout = useCallback(async () => {
    try {
      await api<void>('/auth/logout/', { method: 'POST', ignoreUnauthorized: true });
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) throw error;
    }
    // Drop everything cached for the previous user.
    queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== ME_KEY[0] });
    setSessionExpired(false);
    queryClient.setQueryData(ME_KEY, null);
  }, [queryClient]);

  const value = useMemo<AuthState>(
    () => ({
      user: me.data ?? null,
      isLoading: me.isPending,
      isError: me.isError,
      sessionExpired,
      retry: () => void me.refetch(),
      login,
      logout,
    }),
    [me, sessionExpired, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>');
  return context;
}
