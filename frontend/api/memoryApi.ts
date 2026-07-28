import { apiRequest } from './apiClient';

export interface BackendMemoryItem {
  id: string;
  user_id: string;
  key: string;
  value: string;
  category: string;
  source: string;
  confidence: number;
  enabled: boolean;
  created_at: string;
  updated_at: string;
}

export const memoryApi = {
  list(): Promise<BackendMemoryItem[]> {
    return apiRequest<BackendMemoryItem[]>('/memory');
  },

  create(payload: {
    key: string;
    value: string;
    category?: string;
    source?: string;
    confidence?: number;
    enabled?: boolean;
  }): Promise<BackendMemoryItem> {
    return apiRequest<BackendMemoryItem>('/memory', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  update(memoryId: string, payload: Partial<Pick<BackendMemoryItem, 'key' | 'value' | 'category' | 'source' | 'confidence' | 'enabled'>>): Promise<BackendMemoryItem> {
    return apiRequest<BackendMemoryItem>(`/memory/${memoryId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  remove(memoryId: string): Promise<void> {
    return apiRequest<void>(`/memory/${memoryId}`, { method: 'DELETE' });
  },
};
