import { axiosInstance } from './axiosInstance';

export interface UploadArtifactResponse {
  artifact_id: string;
  artifact_type: string;
  mime_type: string;
  storage_uri: string;
  size_bytes: number;
  created_at: string;
}

export interface UploadKBDocumentResponse {
  document_id: string;
  name: string;
  source_type: string;
  storage_uri: string;
  status: string;
  sha256: string;
  uploaded_by: string;
  created_at: string;
}

export const filesApi = {
  // Upload artifact (admin only)
  uploadArtifact: async (file: File, artifactType?: string): Promise<UploadArtifactResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    if (artifactType) {
      formData.append('artifact_type', artifactType);
    }

    const response = await axiosInstance.post<UploadArtifactResponse>(
      '/files/artifacts',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  },

  // Download artifact
  downloadArtifact: async (artifactId: string): Promise<Blob> => {
    const response = await axiosInstance.get(`/files/artifacts/${artifactId}`, {
      responseType: 'blob',
    });
    return response.data;
  },

  // Get artifact URL
  getArtifactUrl: (artifactId: string): string => {
    return `/files/artifacts/${artifactId}`;
  },

  // Upload KB document (admin only)
  uploadKBDocument: async (file: File): Promise<UploadKBDocumentResponse> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await axiosInstance.post<UploadKBDocumentResponse>(
      '/files/kb',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  },

  // Download KB document (admin only)
  downloadKBDocument: async (documentId: string): Promise<Blob> => {
    const response = await axiosInstance.get(`/files/kb/${documentId}`, {
      responseType: 'blob',
    });
    return response.data;
  },
};
