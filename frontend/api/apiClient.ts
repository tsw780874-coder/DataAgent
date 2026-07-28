import { authStorage } from '../auth/storage';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export class ApiError extends Error {
  status: number;
  payload: unknown;

  constructor(message: string, status: number, payload: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

type RequestOptions = RequestInit & {
  skipAuth?: boolean;
  skipRefresh?: boolean;
};

async function parseResponse(response: Response) {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await executeRequest(path, options);
  const payload = await parseResponse(response);

  if (response.status === 401 && !options.skipAuth && !options.skipRefresh) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      const retryResponse = await executeRequest(path, { ...options, skipRefresh: true });
      const retryPayload = await parseResponse(retryResponse);
      if (!retryResponse.ok) {
        throw new ApiError(`API request failed: ${retryResponse.status}`, retryResponse.status, retryPayload);
      }
      return retryPayload as T;
    }
  }

  if (!response.ok) {
    if (response.status === 401) {
      authStorage.clear();
    }
    throw new ApiError(`API request failed: ${response.status}`, response.status, payload);
  }

  return payload as T;
}

async function executeRequest(path: string, options: RequestOptions = {}): Promise<Response> {
  const headers = new Headers(options.headers);
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }

  const tokens = authStorage.readTokens();
  if (!options.skipAuth && tokens?.accessToken) {
    headers.set('Authorization', `Bearer ${tokens.accessToken}`);
  }

  return fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
}

async function refreshAccessToken(): Promise<boolean> {
  const tokens = authStorage.readTokens();
  if (!tokens?.refreshToken) {
    authStorage.clear();
    return false;
  }

  const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refreshToken: tokens.refreshToken }),
  });
  const payload = await parseResponse(response) as {
    accessToken?: string;
    refreshToken?: string;
    access_token?: string;
    refresh_token?: string;
  } | null;

  if (!response.ok || !payload) {
    authStorage.clear();
    return false;
  }

  const accessToken = payload.accessToken || payload.access_token;
  const refreshToken = payload.refreshToken || payload.refresh_token || tokens.refreshToken;
  if (!accessToken) {
    authStorage.clear();
    return false;
  }

  authStorage.saveTokens({ accessToken, refreshToken });
  return true;
}
