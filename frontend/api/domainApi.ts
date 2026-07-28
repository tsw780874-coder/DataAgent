import { apiRequest } from './apiClient';

export interface DomainAnalysisTemplate {
  name: string;
  goal: string;
  steps: string[];
  required_metrics: string[];
}

export interface DomainMetricInfo {
  name: string;
  description: string;
  expression?: string;
  source_column?: string;
}

export interface DomainPluginInfo {
  name: string;
  display_name: string;
  description?: string;
  status: 'active' | 'placeholder' | string;
  keywords?: string[];
  metrics?: DomainMetricInfo[];
  data_sources?: string[];
  analysis_types?: string[];
  business_rules?: string[];
  workflow_name: string;
  analysis_template: DomainAnalysisTemplate;
}

export const domainApi = {
  list(): Promise<DomainPluginInfo[]> {
    return apiRequest<DomainPluginInfo[]>('/domains');
  },
};
