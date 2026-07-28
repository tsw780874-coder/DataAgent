import { apiRequest } from './apiClient';

export interface ReportSection {
  heading: string;
  body: string;
}

export interface BackendReport {
  id: string;
  task_id: string;
  user_id: string;
  title: string;
  summary: string;
  sections: ReportSection[];
  question: string;
  datasource_id: string | null;
  format: string;
  created_at: string;
  updated_at: string;
  metadata: Record<string, unknown>;
}

export const reportApi = {
  list(): Promise<BackendReport[]> {
    return apiRequest<BackendReport[]>('/reports');
  },

  get(reportId: string): Promise<BackendReport> {
    return apiRequest<BackendReport>(`/reports/${reportId}`);
  },

  exportMarkdown(reportId: string): Promise<string> {
    return apiRequest<string>(`/reports/${reportId}/export`, {
      headers: { Accept: 'text/markdown' },
    });
  },
};
