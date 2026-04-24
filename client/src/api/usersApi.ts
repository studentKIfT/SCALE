import { axiosInstance } from './axiosInstance';

export const usersApi = {
  // Promote user to admin (admin only)
  promoteToAdmin: async (email?: string, username?: string): Promise<{ message: string }> => {
    const response = await axiosInstance.post<{ message: string }>('/users/admin/promote', {
      email,
      username,
    });
    return response.data;
  },

  // Strip user from admin role (admin only)
  stripFromAdmin: async (email?: string, username?: string): Promise<{ message: string }> => {
    const response = await axiosInstance.post<{ message: string }>('/users/admin/strip', {
      email,
      username,
    });
    return response.data;
  },
};
