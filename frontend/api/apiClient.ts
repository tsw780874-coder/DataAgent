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

export function formatApiErrorDetail(payload: unknown, fallback: string): string {
  if (typeof payload === 'string') return payload;
  if (!payload || typeof payload !== 'object') return fallback;

  const record = payload as Record<string, unknown>;
  const detail = record.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === 'string') return item;
        if (!item || typeof item !== 'object') return '';
        const error = item as Record<string, unknown>;
        const loc = Array.isArray(error.loc) ? error.loc.map(String).join('.') : '';
        const msg = typeof error.msg === 'string' ? error.msg : '';
        if (loc && msg) return `${loc}: ${msg}`;
        return msg || loc;
      })
      .filter(Boolean);
    if (messages.length > 0) return messages.join('; ');
  }

  if (typeof record.message === 'string') return record.message;
  return fallback;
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
        throw new ApiError(formatApiErrorDetail(retryPayload, `API request failed: ${retryResponse.status}`), retryResponse.status, retryPayload);
      }
      return retryPayload as T;
    }
  }

  if (!response.ok) {
    if (response.status === 401) {
      authStorage.clear();
    }
    throw new ApiError(formatApiErrorDetail(payload, `API request failed: ${response.status}`), response.status, payload);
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
