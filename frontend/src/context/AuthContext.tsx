import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { fetchAuthStatus, fetchMe, login as apiLogin } from '../api/client';
import type { UserInfo } from '../types';

interface AuthContextValue {
  user: UserInfo | null;
  loading: boolean;
  authEnabled: boolean;
  login: (username: string, password: string, plant: string) => Promise<void>;
  enterGuestMode: () => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const GUEST_USER: UserInfo = {
  employeeId: 'guest',
  department: 'Development',
  username: 'guest',
  plant: 'TPE',
};

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(() => {
    const raw = localStorage.getItem('watchdog_user');
    return raw ? JSON.parse(raw) : null;
  });
  const [authEnabled, setAuthEnabled] = useState(true);
  const [loading, setLoading] = useState(true);

  const applyGuestMode = () => {
    localStorage.setItem('watchdog_token', 'guest-token');
    localStorage.setItem('watchdog_user', JSON.stringify(GUEST_USER));
    setUser(GUEST_USER);
  };

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setLoading(false);
    }, 10000);

    fetchAuthStatus()
      .then(async (status) => {
        setAuthEnabled(status.enabled);
        if (!status.enabled) {
          applyGuestMode();
          return;
        }
        const token = localStorage.getItem('watchdog_token');
        if (!token) return;
        const me = await fetchMe();
        setUser(me);
        localStorage.setItem('watchdog_user', JSON.stringify(me));
      })
      .catch(() => {
        setAuthEnabled(false);
        applyGuestMode();
      })
      .finally(() => {
        window.clearTimeout(timeout);
        setLoading(false);
      });

    return () => window.clearTimeout(timeout);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      authEnabled,
      enterGuestMode: applyGuestMode,
      login: async (username, password, plant) => {
        const data = await apiLogin(username, password, plant);
        localStorage.setItem('watchdog_token', data.access_token);
        localStorage.setItem('watchdog_user', JSON.stringify(data.user));
        setUser(data.user);
      },
      logout: () => {
        localStorage.removeItem('watchdog_token');
        localStorage.removeItem('watchdog_user');
        setUser(null);
        if (!authEnabled) {
          applyGuestMode();
        }
      },
    }),
    [user, loading, authEnabled],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
