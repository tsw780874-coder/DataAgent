import { apiRequest } from './apiClient';

export interface BackendModelInfo {
  id: string;
  provider: 'deepseek' | 'qwen' | 'glm' | 'groq';
  display_name: string;
  task_profile: string;
  api_key_configured: boolean;
  enabled: boolean;
  timeout_seconds: number;
  max_retries: number;
}

export interface BackendModelRoute {
  primary_model: string;
  fallback_models: string[];
  candidates: string[];
  manual_override?: boolean;
}

export interface BackendModelHealth {
  status: 'ok' | 'degraded';
  total_models: number;
  configured_models: number;
  missing_models: string[];
  configured_model_ids: string[];
}

export interface BackendModelPingResult {
  ok: boolean;
  model: string;
  provider: string;
  content_preview: string;
  usage: Record<string, unknown>;
}

export interface BackendModelDefault {
  default_model: string | null;
}

export const modelApi = {
  list(): Promise<BackendModelInfo[]> {
    return apiRequest<BackendModelInfo[]>('/models');
  },

  routes(): Promise<Record<string, BackendModelRoute>> {
    return apiRequest<Record<string, BackendModelRoute>>('/models/routes');
  },

  health(): Promise<BackendModelHealth> {
    return apiRequest<BackendModelHealth>('/models/health');
  },

  test(model: string): Promise<BackendModelPingResult> {
    return apiRequest<BackendModelPingResult>('/models/test', {
      method: 'POST',
      body: JSON.stringify({
        model,
        prompt: '用中文回复：pong',
        timeout_seconds: 30,
      }),
    });
  },

  getDefault(): Promise<BackendModelDefault> {
    return apiRequest<BackendModelDefault>('/models/default');
  },

  saveDefault(defaultModel: string | null): Promise<BackendModelDefault> {
    return apiRequest<BackendModelDefault>('/models/default', {
      method: 'PUT',
      body: JSON.stringify({ default_model: defaultModel }),
    });
  },
};
