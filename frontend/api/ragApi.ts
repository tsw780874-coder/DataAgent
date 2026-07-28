import { apiRequest } from './apiClient';

export interface RagImportPayload {
  source_path: string;
  domains?: string[];
  dry_run?: boolean;
}

export interface RagImportResult {
  status: string;
  documents_found: number;
  documents_parsed: number;
  chunks_created: number;
  chunks_embedded: number;
  chunks_inserted: number;
  collection_name: string;
  errors: string[];
}

export interface RagImportHistoryRecord extends RagImportResult {
  id: string;
  source_path: string;
  domains: string[];
  dry_run: boolean;
  created_by_user_id: string;
  created_at: string;
}

export interface RagSearchPayload {
  query: string;
  domain?: string | null;
  top_k?: number;
}

export interface RagSearchChunk {
  chunk_id: string;
  document_id: string;
  title: string;
  content: string;
  domain: string;
  source_name: string;
  source_url: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface RagSearchResult {
  query: string;
  domain?: string | null;
  top_k: number;
  chunks: RagSearchChunk[];
}

export const ragApi = {
  importDocuments(payload: RagImportPayload): Promise<RagImportResult> {
    return apiRequest<RagImportResult>('/rag/import', {
      method: 'POST',
      body: JSON.stringify({ domains: [], dry_run: true, ...payload }),
    });
  },

  listImports(limit = 50): Promise<RagImportHistoryRecord[]> {
    return apiRequest<RagImportHistoryRecord[]>(`/rag/imports?limit=${limit}`);
  },

  search(payload: RagSearchPayload): Promise<RagSearchResult> {
    return apiRequest<RagSearchResult>('/rag/search', {
      method: 'POST',
      body: JSON.stringify({ top_k: 5, ...payload }),
    });
  },
};
