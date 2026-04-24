import { axiosInstance } from './axiosInstance';

export interface KBDocument {
  document_id: string;
  name: string;
  source_type: string;
  storage_uri: string;
  status: string;
  sha256: string;
  uploaded_by: string;
  created_at: string;
}

export interface ListDocumentsResponse {
  documents: KBDocument[];
  total: number;
}

export interface RegisterDocumentRequest {
  name: string;
  source_type: string;
  storage_uri: string;
  sha256: string;
}

export interface SyncResponse {
  job_id: string;
  ingested: number;
  failed: number;
  deprecated_removed: number;
  errors: Array<{
    document_id: string;
    error: string;
  }>;
}

export const kbApi = {
  // List all KB documents
  listDocuments: async (): Promise<ListDocumentsResponse> => {
    const response = await axiosInstance.get<ListDocumentsResponse>('/kb/documents');
    return response.data;
  },

  // Register new document
  registerDocument: async (data: RegisterDocumentRequest): Promise<KBDocument> => {
    const response = await axiosInstance.post<KBDocument>('/kb/documents', data);
    return response.data;
  },

  // Delete document
  deleteDocument: async (documentId: string): Promise<{ message: string }> => {
    const response = await axiosInstance.delete<{ message: string }>('/kb/documents', {
      data: { document_id: documentId },
    });
    return response.data;
  },

  // Sync knowledge base
  syncKB: async (): Promise<SyncResponse> => {
    const response = await axiosInstance.post<SyncResponse>('/kb/sync');
    return response.data;
  },
};
