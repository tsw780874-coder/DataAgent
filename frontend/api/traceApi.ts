import { AgentTaskEvent, AgentTaskStatus } from './agentApi';
import { apiRequest } from './apiClient';

export interface AgentTraceToolCall {
  id: string;
  task_id: string;
  node: string;
  tool_name: string;
  event: AgentTaskStatus;
  parameters: Record<string, unknown>;
  result: Record<string, unknown>;
  created_at: string;
}

export interface AgentTrace {
  task_id: string;
  user_id: string;
  user_input: string;
  status: AgentTaskStatus;
  domain: string;
  datasource_id: string | null;
  created_at: string;
  updated_at: string;
  duration_ms: number;
  error: string | null;
  plan: Record<string, unknown> | null;
  sql: string | null;
  sql_plan: Record<string, unknown> | null;
  analysis: Record<string, unknown> | null;
  chart: Record<string, unknown> | null;
  report: {
    title?: string;
    summary?: string;
    sections?: Array<{ heading: string; body: string }>;
  } | null;
  row_count: number | null;
  events: AgentTaskEvent[];
  tool_calls: AgentTraceToolCall[];
  model_calls: unknown[];
  token_usage: {
    input_tokens: number;
    output_tokens: number;
    total_tokens: number;
  };
}

export const traceApi = {
  get(taskId: string): Promise<AgentTrace> {
    return apiRequest<AgentTrace>(`/trace/${taskId}`);
  },
};
