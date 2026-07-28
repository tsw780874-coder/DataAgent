import { apiRequest } from './apiClient';

export type BackendChatRole = 'user' | 'assistant' | 'system';

export interface BackendChatSession {
  id: string;
  user_id: string;
  title: string;
  mode: string;
  datasource_id?: string | null;
  messages_count: number;
  created_at: string;
  updated_at: string;
  archived_at?: string | null;
}

export interface BackendChatMessage {
  id: string;
  session_id: string;
  user_id: string;
  role: BackendChatRole;
  content: string;
  model_used?: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export const chatApi = {
  listSessions(): Promise<BackendChatSession[]> {
    return apiRequest<BackendChatSession[]>('/chat/sessions');
  },

  createSession(payload: { title?: string; mode?: string; datasource_id?: string | null }): Promise<BackendChatSession> {
    return apiRequest<BackendChatSession>('/chat/sessions', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  updateSession(sessionId: string, payload: { title?: string; mode?: string; datasource_id?: string | null }): Promise<BackendChatSession> {
    return apiRequest<BackendChatSession>(`/chat/sessions/${sessionId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  deleteSession(sessionId: string): Promise<void> {
    return apiRequest<void>(`/chat/sessions/${sessionId}`, { method: 'DELETE' });
  },

  listMessages(sessionId: string): Promise<BackendChatMessage[]> {
    return apiRequest<BackendChatMessage[]>(`/chat/sessions/${sessionId}/messages`);
  },

  addMessage(
    sessionId: string,
    payload: { role: BackendChatRole; content: string; model_used?: string | null; metadata?: Record<string, unknown> },
  ): Promise<BackendChatMessage> {
    return apiRequest<BackendChatMessage>(`/chat/sessions/${sessionId}/messages`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
};
