import { apiRequest } from './apiClient';

export interface ComplianceDocument {
  id: string;
  code: string;
  title: string;
  version: string;
  content: string;
  required: boolean;
  active: boolean;
  created_at: string;
}

export interface UserAgreement {
  id: string;
  user_id: string;
  document_id: string;
  code: string;
  version: string;
  accepted_at: string;
}

export const complianceApi = {
  listDocuments(): Promise<ComplianceDocument[]> {
    return apiRequest<ComplianceDocument[]>('/compliance/documents');
  },

  listMyAgreements(): Promise<UserAgreement[]> {
    return apiRequest<UserAgreement[]>('/compliance/my-agreements');
  },

  accept(documentId: string): Promise<UserAgreement> {
    return apiRequest<UserAgreement>(`/compliance/documents/${documentId}/accept`, { method: 'POST' });
  },
};
