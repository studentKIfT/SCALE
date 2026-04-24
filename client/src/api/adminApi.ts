import { axiosInstance } from './axiosInstance';

export interface AdminUser {
  id: string;
  username: string;
  email: string;
}

export const adminApi = {
  listAdmins: async (): Promise<AdminUser[]> => {
    const response = await axiosInstance.get<{ admins: AdminUser[] }>('/users/admin/list');
    return response.data.admins;
  },

  promote: async (identifier: string): Promise<{ message: string }> => {
    const payload = identifier.includes('@')
      ? { email: identifier }
      : { username: identifier };
    const response = await axiosInstance.post<{ message: string }>('/users/admin/promote', payload);
    return response.data;
  },

  strip: async (username: string): Promise<{ message: string }> => {
    const response = await axiosInstance.post<{ message: string }>('/users/admin/strip', { username });
    return response.data;
  },
};
