import { apiRequest } from './apiClient';

export interface DataAssetRecord {
  dataset_id: string;
  title: string;
  domain: string;
  subdomain: string;
  csv_path: string;
  metadata_path: string;
  source_name: string;
  source_url: string;
  format: string;
  row_count: number;
  column_count: number;
  tags: string[];
  metadata: Record<string, unknown>;
}

export interface DataAssetImportPayload {
  source_path: string;
  domains?: string[];
}

export interface DataAssetImportResult {
  status: string;
  assets_found: number;
  assets_imported: number;
  assets: DataAssetRecord[];
  errors: string[];
}

export const dataAssetsApi = {
  list(domain?: string): Promise<DataAssetRecord[]> {
    const params = domain ? `?domain=${encodeURIComponent(domain)}` : '';
    return apiRequest<DataAssetRecord[]>(`/data-assets${params}`);
  },

  get(datasetId: string): Promise<DataAssetRecord> {
    return apiRequest<DataAssetRecord>(`/data-assets/${encodeURIComponent(datasetId)}`);
  },

  importAssets(payload: DataAssetImportPayload): Promise<DataAssetImportResult> {
    return apiRequest<DataAssetImportResult>('/data-assets/import', {
      method: 'POST',
      body: JSON.stringify({ domains: [], ...payload }),
    });
  },
};
