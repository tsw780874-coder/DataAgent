import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { authApi } from '../api/authApi';
import { AuthState, AuthUser, LoginRequest, RegisterRequest, UserRole } from './authTypes';
import { isAdminRole } from './permissions';
import { authStorage } from './storage';

interface AuthContextValue extends AuthState {
  isAuthenticated: boolean;
  login: (payload: LoginRequest) => Promise<AuthUser>;
  register: (payload: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
  refreshAuthToken: () => Promise<void>;
  loadCurrentUser: () => Promise<void>;
  hasRole: (role: UserRole) => boolean;
  isAdmin: () => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const storedTokens = authStorage.readTokens();
  const storedUser = authStorage.readUser();
  const [state, setState] = useState<AuthState>({
    user: storedUser,
    accessToken: storedTokens?.accessToken || null,
    refreshToken: storedTokens?.refreshToken || null,
    status: storedTokens?.accessToken ? 'checking' : 'unauthenticated',
  });

  const clearAuth = () => {
    authStorage.clear();
    setState({
      user: null,
      accessToken: null,
      refreshToken: null,
      status: 'unauthenticated',
    });
  };

  const loadCurrentUser = async () => {
    const user = await authApi.me();
    authStorage.saveUser(user);
    const tokens = authStorage.readTokens();
    setState({
      user,
      accessToken: tokens?.accessToken || state.accessToken,
      refreshToken: tokens?.refreshToken || state.refreshToken,
      status: 'authenticated',
    });
  };

  const refreshAuthToken = async () => {
    const tokens = authStorage.readTokens();
    if (!tokens?.refreshToken) {
      clearAuth();
      return;
    }
    const nextTokens = await authApi.refresh(tokens.refreshToken);
    authStorage.saveTokens(nextTokens);
    setState((current) => ({
      ...current,
      accessToken: nextTokens.accessToken,
      refreshToken: nextTokens.refreshToken,
    }));
  };

  useEffect(() => {
    const bootstrap = async () => {
      const tokens = authStorage.readTokens();
      if (!tokens?.accessToken) {
        clearAuth();
        return;
      }

      try {
        await loadCurrentUser();
      } catch {
        try {
          await refreshAuthToken();
          await loadCurrentUser();
        } catch {
          clearAuth();
        }
      }
    };

    void bootstrap();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const value = useMemo<AuthContextValue>(() => ({
    ...state,
    isAuthenticated: state.status === 'authenticated' && Boolean(state.user && state.accessToken),
    async login(payload) {
      const response = await authApi.login(payload);
      authStorage.saveTokens({
        accessToken: response.accessToken,
        refreshToken: response.refreshToken,
      });
      authStorage.saveUser(response.user);
      setState({
        user: response.user,
        accessToken: response.accessToken,
        refreshToken: response.refreshToken,
        status: 'authenticated',
      });
      return response.user;
    },
    async register(payload) {
      await authApi.register(payload);
    },
    async logout() {
      try {
        if (authStorage.readTokens()?.accessToken) {
          await authApi.logout();
        }
      } finally {
        clearAuth();
      }
    },
    refreshAuthToken,
    loadCurrentUser,
    hasRole(role) {
      return state.user?.role === role;
    },
    isAdmin() {
      return isAdminRole(state.user?.role);
    },
  }), [state]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return context;
}
