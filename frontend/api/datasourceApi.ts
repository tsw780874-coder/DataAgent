import { apiRequest } from './apiClient';

export type BackendDataSourceType = 'sqlite' | 'postgresql' | 'duckdb';

export interface BackendDataSource {
  id: string;
  name: string;
  type: BackendDataSourceType;
  owner_user_id: string;
  config_summary: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface CreateDataSourcePayload {
  name: string;
  type: BackendDataSourceType;
  config: Record<string, unknown>;
}

export interface DataSourceTestResult {
  ok: boolean;
  message: string;
  table_count: number;
}

export interface ColumnSchema {
  name: string;
  data_type: string;
  nullable: boolean;
}

export interface TableSchema {
  name: string;
  columns: ColumnSchema[];
}

export interface DataSourceSchema {
  tables: TableSchema[];
}

export interface DataSourceSample {
  sql: string;
  rows: Array<Record<string, unknown>>;
  row_count: number;
}

export const datasourceApi = {
  list(): Promise<BackendDataSource[]> {
    return apiRequest<BackendDataSource[]>('/datasources');
  },

  create(payload: CreateDataSourcePayload): Promise<BackendDataSource> {
    return apiRequest<BackendDataSource>('/datasources', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  test(datasourceId: string): Promise<DataSourceTestResult> {
    return apiRequest<DataSourceTestResult>(`/datasources/${datasourceId}/test`, {
      method: 'POST',
    });
  },

  schema(datasourceId: string): Promise<DataSourceSchema> {
    return apiRequest<DataSourceSchema>(`/datasources/${datasourceId}/schema`);
  },

  sample(datasourceId: string, table: string, limit = 20): Promise<DataSourceSample> {
    const params = new URLSearchParams({ table, limit: String(limit) });
    return apiRequest<DataSourceSample>(`/datasources/${datasourceId}/sample?${params.toString()}`);
  },
};
