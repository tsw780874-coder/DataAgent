import { apiRequest } from './apiClient';

export interface OnlineSearchConfig {
  enabled: boolean;
  provider: string;
  configured_providers: Record<string, boolean>;
  timeout_seconds: number;
  updated_at?: string | null;
}

export interface OnlineSearchConfigUpdate {
  enabled: boolean;
  provider: string;
  tavily_api_key?: string;
  brave_search_api_key?: string;
  baidu_qianfan_search_api_key?: string;
  tianapi_hot_rank_api_key?: string;
  alapi_hot_rank_api_key?: string;
  timeout_seconds?: number;
}

export interface OnlineSearchTestResult {
  ok: boolean;
  provider: string;
  message: string;
  result_count: number;
}

export interface OnlineSearchLog {
  id: string;
  user_id: string;
  provider: string;
  query: string;
  ok: boolean;
  result_count: number;
  error: string;
  created_at: string;
}

export const onlineSearchApi = {
  getConfig(): Promise<OnlineSearchConfig> {
    return apiRequest<OnlineSearchConfig>('/online-search/config');
  },

  saveConfig(payload: OnlineSearchConfigUpdate): Promise<OnlineSearchConfig> {
    return apiRequest<OnlineSearchConfig>('/online-search/config', {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  },

  testConnection(query: string, provider?: string): Promise<OnlineSearchTestResult> {
    return apiRequest<OnlineSearchTestResult>('/online-search/test', {
      method: 'POST',
      body: JSON.stringify({ query, provider }),
    });
  },

  listLogs(limit = 50): Promise<OnlineSearchLog[]> {
    return apiRequest<OnlineSearchLog[]>(`/online-search/logs?limit=${limit}`);
  },
};
