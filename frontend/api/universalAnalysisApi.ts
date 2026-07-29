import { ApiError, apiRequest, formatApiErrorDetail } from './apiClient';
import { authStorage } from '../auth/storage';

export interface UniversalAnalysisRunRequest {
  question: string;
  datasource_id?: string;
  sql?: string;
  table_name?: string;
  metric_column?: string;
  time_column?: string;
  dimension_column?: string;
  limit?: number;
  allow_online_search?: boolean;
  online_search_config?: Record<string, unknown>;
}

export interface UniversalSqlPlanRequest {
  question: string;
  datasource_id: string;
}

export interface UniversalSqlPlan {
  audit_id: string;
  requires_review: boolean;
  read_only: boolean;
  audit: {
    original_sql: string;
    sanitized_sql: string;
    allowed: boolean;
    read_only: boolean;
    requires_review: boolean;
    tables: string[];
    columns: string[];
    sensitive_columns: string[];
    violations: string[];
  };
  domain_intent: {
    domain: string;
    sub_domain?: string;
    intent: string;
    analysis_types: string[];
    confidence: number;
    routing_strategy: string;
  };
  sql_plan: {
    sql: string;
    table_name: string;
    date_column: string | null;
    metric_column: string;
    execution_metric_alias: string;
  };
  semantic_context: {
    domain: string;
    metric_count: number;
    business_rule_count: number;
  };
  execution_request: UniversalAnalysisRunRequest;
}

export interface SqlPlanAuditRecord {
  id: string;
  user_id: string;
  datasource_id: string;
  question: string;
  audit: {
    original_sql: string;
    sanitized_sql: string;
    allowed: boolean;
    read_only: boolean;
    requires_review: boolean;
    tables: string[];
    columns: string[];
    sensitive_columns: string[];
    violations: string[];
  };
  created_at: string;
}

export interface UniversalWorkflowStep {
  step_id: string;
  component: string;
  description?: string;
  inputs?: string[];
  outputs?: string[];
  retryable?: boolean;
}

export interface UniversalWorkflowTemplate {
  template_name: string;
  description: string;
  intent: string;
  required_analysis_skills: string[];
  pipeline: UniversalWorkflowStep[];
}

export interface UniversalAnalysisCapability {
  analysis_skills: string[];
  data_connectors: string[];
  planning_capabilities?: string[];
  workflow_templates: string[];
}

export interface DataRequirementPlan {
  question: string;
  domain_intent: {
    domain: string;
    sub_domain?: string;
    intent: string;
    analysis_types: string[];
    confidence: number;
    routing_strategy: string;
  };
  intent: string;
  required_sources: Array<{
    source_type: string;
    purpose: string;
    freshness_days: number | null;
    required: boolean;
  }>;
  analysis_skills: string[];
  requires_citations: boolean;
  missing_source_policy: string;
  notes: string[];
}

export interface UniversalAnalysisResult {
  question: string;
  domain_intent: {
    domain: string;
    sub_domain?: string;
    intent: string;
    analysis_types: string[];
    confidence: number;
    routing_strategy: string;
  };
  workflow_template: UniversalWorkflowTemplate;
  selected_data_source: {
    source_id: string;
    connector_type: string;
    reason: string;
  };
  data: {
    source_id: string;
    connector_type: string;
    query: string;
    row_count: number;
  };
  analysis_results: Array<{
    skill_name: string;
    summary: Record<string, unknown>;
    evidence: Record<string, unknown>;
    warnings: string[];
  }>;
  chart: Record<string, unknown>;
  report: {
    title: string;
    summary: string;
    sections: Array<{ heading: string; body: string }>;
  };
  trace: {
    workflow_name: string;
    steps: Array<{ name: string; status: string; metadata: Record<string, unknown> }>;
  };
  retrieval_summary?: {
    status: string;
    confidence: number;
    sources: Record<
      string,
      {
        source_id: string;
        level?: string;
        provider?: string;
        row_count?: number;
        credibility?: number;
        freshness?: number;
        score?: number;
      }
    >;
    failures?: Array<{
      source_id: string;
      level: string;
      source_type: string;
      error: string;
    }>;
  };
  citations?: Array<{
    title: string;
    url: string;
    source: string;
    published_at?: string | null;
    snippet: string;
  }>;
}

export const universalAnalysisApi = {
  listTemplates(): Promise<UniversalWorkflowTemplate[]> {
    return apiRequest<UniversalWorkflowTemplate[]>('/universal-analysis/templates');
  },

  listCapabilities(): Promise<UniversalAnalysisCapability> {
    return apiRequest<UniversalAnalysisCapability>('/universal-analysis/capabilities');
  },

  planDataRequirements(question: string): Promise<DataRequirementPlan> {
    return apiRequest<DataRequirementPlan>('/universal-analysis/data-requirements', {
      method: 'POST',
      body: JSON.stringify({ question }),
    });
  },

  run(request: UniversalAnalysisRunRequest): Promise<UniversalAnalysisResult> {
    return apiRequest<UniversalAnalysisResult>('/universal-analysis/run', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },

  createSqlPlan(request: UniversalSqlPlanRequest): Promise<UniversalSqlPlan> {
    return apiRequest<UniversalSqlPlan>('/universal-analysis/sql-plan', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },

  listSqlAudits(): Promise<SqlPlanAuditRecord[]> {
    return apiRequest<SqlPlanAuditRecord[]>('/universal-analysis/sql-audits');
  },

  getSqlAudit(auditId: string): Promise<SqlPlanAuditRecord> {
    return apiRequest<SqlPlanAuditRecord>(`/universal-analysis/sql-audits/${auditId}`);
  },

  /** SSE streaming analysis with progress events. */
  runStream(
    request: UniversalAnalysisRunRequest,
    onEvent: (event: string, data: unknown) => void,
    onError?: (error: Error) => void,
  ): AbortController {
    const controller = new AbortController();
    const token = authStorage.readTokens()?.accessToken;
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    };
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    fetch('/api/v1/universal-analysis/run/stream', {
      method: 'POST',
      headers,
      body: JSON.stringify(request),
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) {
          const text = await response.text();
          let payload: unknown = text;
          try {
            payload = text ? JSON.parse(text) : null;
          } catch {
            payload = text;
          }
          throw new ApiError(formatApiErrorDetail(payload, `HTTP ${response.status}`), response.status, payload);
        }
        const reader = response.body?.getReader();
        if (!reader) throw new Error('No response body');
        const decoder = new TextDecoder();
        let buffer = '';
        let currentEvent = '';
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';
          for (const line of lines) {
            if (line.startsWith('event: ')) {
              currentEvent = line.slice(7).trim();
            } else if (line.startsWith('data: ')) {
              try {
                const parsed = JSON.parse(line.slice(6));
                onEvent(currentEvent || 'message', parsed);
              } catch {
                onEvent(currentEvent || 'message', line.slice(6));
              }
              currentEvent = '';
            }
          }
        }
      })
      .catch((err) => {
        if (err.name !== 'AbortError' && onError) {
          onError(err);
        }
      });

    return controller;
  },
};
