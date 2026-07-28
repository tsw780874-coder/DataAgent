import { apiRequest } from './apiClient';

export type AgentTaskStatus =
  | 'queued'
  | 'thinking'
  | 'planning'
  | 'schema_inspecting'
  | 'semantic_resolving'
  | 'sql_generating'
  | 'sql_executing'
  | 'analyzing'
  | 'chart_generating'
  | 'report_generating'
  | 'completed'
  | 'failed';

export interface AgentTaskResult {
  domain: string;
  plan: {
    goal: string;
    steps: string[];
  };
  sql: string;
  row_count: number;
  analysis: {
    trend: {
      direction: string;
      change_rate: number;
      first_value: number;
      last_value: number;
    };
    anomalies: Array<Record<string, unknown>>;
    row_count: number;
  };
  chart: {
    kind: string;
    x: string | null;
    y: string;
    title: string;
    data: Array<Record<string, unknown>>;
  };
  report: {
    title: string;
    summary: string;
    sections: Array<{ heading: string; body: string }>;
  };
}

export interface AgentTask {
  id: string;
  user_id: string;
  question: string;
  status: AgentTaskStatus;
  domain: string;
  datasource_id: string | null;
  result: AgentTaskResult | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentTaskEvent {
  id: string;
  task_id: string;
  event: AgentTaskStatus;
  node: string;
  payload: Record<string, unknown>;
  created_at: string;
}

function parseSseEvents(raw: string): AgentTaskEvent[] {
  return raw
    .split(/\n\n+/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block) => {
      const dataLine = block.split('\n').find((line) => line.startsWith('data: '));
      if (!dataLine) return null;
      try {
        return JSON.parse(dataLine.slice(6)) as AgentTaskEvent;
      } catch {
        return null;
      }
    })
    .filter((event): event is AgentTaskEvent => Boolean(event));
}

export const agentApi = {
  listTasks(): Promise<AgentTask[]> {
    return apiRequest<AgentTask[]>('/agent/tasks');
  },

  createTask(payload: { question: string; datasource_id?: string; domain?: string }): Promise<AgentTask> {
    return apiRequest<AgentTask>('/agent/tasks', {
      method: 'POST',
      body: JSON.stringify({
        question: payload.question,
        datasource_id: payload.datasource_id || null,
        domain: payload.domain || 'enterprise_operations',
      }),
    });
  },

  getTask(taskId: string): Promise<AgentTask> {
    return apiRequest<AgentTask>(`/agent/tasks/${taskId}`);
  },

  async getTaskEvents(taskId: string): Promise<AgentTaskEvent[]> {
    const raw = await apiRequest<string>(`/agent/tasks/${taskId}/events`, {
      headers: { Accept: 'text/event-stream' },
    });
    return parseSseEvents(raw);
  },
};
