import { useEffect, useRef, useSyncExternalStore, type ReactNode } from 'react';
import { AuthContext } from './auth-context';
import { authService } from '../features/auth/services/auth.service';
import type { LoginRequest } from '../features/auth/types/auth.types';
import { clearSession, getSession, startSession, subscribeSession, updateSessionUser, type Session } from '../services/session';

interface AuthProviderProps { children: ReactNode }

const AUTH_CHANNEL = 'madani-auth';

export function AuthProvider({ children }: AuthProviderProps) {
  const session = useSyncExternalStore<Session | null>(subscribeSession, getSession);
  const authChannel = useRef<BroadcastChannel | null>(null);

  useEffect(() => {
    if (typeof BroadcastChannel === 'undefined') return;
    const channel = new BroadcastChannel(AUTH_CHANNEL);
    authChannel.current = channel;
    channel.onmessage = (event) => {
      if ((event.data as { type?: string } | null)?.type === 'logout') clearSession();
    };
    return () => {
      authChannel.current = null;
      channel.close();
    };
  }, []);

  const login = async (credentials: LoginRequest) => {
    const result = await authService.login(credentials);
    startSession(result);
    return result.user;
  };

  const logout = async () => {
    const current = getSession();
    try {
      await authService.logout(current?.access_token);
    } catch {
      // Tetap keluarkan pengguna di perangkat ini jika server/jaringan gagal.
    } finally {
      clearSession();
      authChannel.current?.postMessage({ type: 'logout' });
    }
  };

  return (
    <AuthContext.Provider value={{
      user: session?.user ?? null,
      accessToken: session?.access_token ?? null,
      isAuthenticated: session !== null,
      login,
      logout,
      updateCurrentUser: updateSessionUser,
    }}>
      {children}
    </AuthContext.Provider>
  );
}