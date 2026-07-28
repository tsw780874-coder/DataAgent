import { AuthTokens, AuthUser, LoginRequest, LoginResponse, RegisterRequest } from '../auth/authTypes';
import { apiRequest } from './apiClient';

type RawLoginResponse = {
  accessToken?: string;
  refreshToken?: string;
  access_token?: string;
  refresh_token?: string;
  user: AuthUser;
};

function normalizeLoginResponse(response: RawLoginResponse): LoginResponse {
  const accessToken = response.accessToken || response.access_token;
  const refreshToken = response.refreshToken || response.refresh_token;
  if (!accessToken || !refreshToken || !response.user) {
    throw new Error('Auth API response missing token or user');
  }
  return {
    accessToken,
    refreshToken,
    user: response.user,
  };
}

export const authApi = {
  async login(payload: LoginRequest): Promise<LoginResponse> {
    const response = await apiRequest<RawLoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
      skipAuth: true,
    });
    return normalizeLoginResponse(response);
  },

  async register(payload: RegisterRequest): Promise<void> {
    await apiRequest('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
      skipAuth: true,
    });
  },

  async me(): Promise<AuthUser> {
    return apiRequest<AuthUser>('/auth/me');
  },

  async refresh(refreshToken: string): Promise<AuthTokens> {
    const response = await apiRequest<{ accessToken?: string; refreshToken?: string; access_token?: string; refresh_token?: string }>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refreshToken }),
      skipAuth: true,
    });
    const accessToken = response.accessToken || response.access_token;
    const nextRefreshToken = response.refreshToken || response.refresh_token || refreshToken;
    if (!accessToken) {
      throw new Error('Refresh API response missing access token');
    }
    return { accessToken, refreshToken: nextRefreshToken };
  },

  async logout(): Promise<void> {
    await apiRequest('/auth/logout', { method: 'POST' });
  }
};
