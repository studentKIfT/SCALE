import { axiosInstance } from './axiosInstance';

export interface ApiKeyEntry {
  provider: string;
  label: string;
  env_var: string;
  has_key: boolean;
  key_preview: string | null;
}

export interface ListApiKeysResponse {
  api_keys: ApiKeyEntry[];
}

export const apiKeysApi = {
  listKeys: async (): Promise<ListApiKeysResponse> => {
    const response = await axiosInstance.get<ListApiKeysResponse>('/admin/settings/api-keys');
    return response.data;
  },

  setKey: async (provider: string, apiKey: string): Promise<ApiKeyEntry> => {
    const response = await axiosInstance.put<ApiKeyEntry>(
      `/admin/settings/api-keys/${provider}`,
      { api_key: apiKey }
    );
    return response.data;
  },

  deleteKey: async (provider: string): Promise<{ message: string }> => {
    const response = await axiosInstance.delete<{ message: string }>(
      `/admin/settings/api-keys/${provider}`
    );
    return response.data;
  },

  deleteKeys: async (providers: string[]): Promise<{ deleted: number }> => {
    const response = await axiosInstance.delete<{ deleted: number }>(
      '/admin/settings/api-keys',
      { data: { providers } }
    );
    return response.data;
  },
};
