import { axiosInstance } from '../api/axiosInstance';
import { sessionsApi } from '../api/sessionsApi';

const AUTH_TOKEN_KEY = 'scale-ui-auth-token';

export interface User {
  id: string;
  username: string;
  email: string;
  role: 'user' | 'admin';
}

export interface UserProfile extends User {
  created_at: string;
  preferences: {
    theme: 'dark' | 'light';
    llm_model: string;
    settings_json: Record<string, unknown>;
    updated_at: string;
  };
}

export interface AuthResponse {
  message: string;
  user: User;
  access_token?: string;
  token?: string;
}

export interface RegisterResponse extends User {
  confirmationToken: string;
  access_token?: string;
  token?: string;
}

export const authService = {
  getToken: (): string | null => {
    if (typeof window === 'undefined') return null;
    return localStorage.getItem(AUTH_TOKEN_KEY);
  },

  setToken: (token: string): void => {
    if (typeof window === 'undefined') return;
    localStorage.setItem(AUTH_TOKEN_KEY, token);
  },

  removeToken: (): void => {
    if (typeof window === 'undefined') return;
    localStorage.removeItem(AUTH_TOKEN_KEY);
  },

  isAuthenticated: (): boolean => {
    return !!authService.getToken();
  },

  login: async (email: string, password: string): Promise<AuthResponse> => {
    try {
      const response = await axiosInstance.post<AuthResponse>('/auth/login', {
        login: email,
        password,
      });
      
      console.log('[Auth] Login successful. Token in cookies.');
      authService.setToken('cookie-based-auth');
      
      // Try to clear guest session cookie and localStorage
      try {
        await sessionsApi.clearGuestSession();
        console.log('[Auth] Guest session cleared');
      } catch (err) {
        // Ignore error if no guest session exists
        console.log('[Auth] No guest session to clear');
      }
      
      if (typeof window !== 'undefined') {
        localStorage.removeItem('guest_access_token');
      }
      
      return response.data;
    } catch (error: unknown) {
      // Extract error message from backend response if available
      if (error && typeof error === 'object' && 'response' in error) {
        const err = error as { response?: { data?: { message?: string; detail?: string; error?: string; email?: string }; status?: number } };
        if (err.response?.status === 403 && err.response?.data?.email) {
          throw new Error('NOT_ACTIVATED:' + err.response.data.email);
        }
        const message = err.response?.data?.message ||
                       err.response?.data?.detail ||
                       err.response?.data?.error ||
                       'Login failed';
        throw new Error(message);
      }
      // Handle network errors
      if (error && typeof error === 'object' && 'message' in error) {
        const err = error as { message: string };
        if (err.message.includes('Network Error') || err.message.includes('ECONNREFUSED')) {
          throw new Error('Cannot connect to server. Please make sure the backend is running.');
        }
      }
      throw error;
    }
  },

  register: async (username: string, email: string, password: string): Promise<RegisterResponse> => {
    try {
      const response = await axiosInstance.post<RegisterResponse>('/auth/register', {
        username,
        email,
        password,
      });
      // Don't authenticate yet - user must confirm email first
      return response.data;
    } catch (error: unknown) {
      // Extract error message from backend response if available
      if (error && typeof error === 'object' && 'response' in error) {
        const err = error as { response?: { data?: { message?: string; detail?: string; error?: string } } };
        const message = err.response?.data?.message || 
                       err.response?.data?.detail || 
                       err.response?.data?.error || 
                       'Registration failed';
        throw new Error(message);
      }
      throw error;
    }
  },

  verifyEmail: async (token: string): Promise<void> => {
    await axiosInstance.post('/auth/verify-email', {
      params: { token },
    });
    // Token is stored in httpOnly cookies after confirmation
    console.log('[Auth] Email verified. Token stored in secure httpOnly cookie.');
  },

  confirmRegistration: async (email: string, code: string): Promise<void> => {
    try {
      await axiosInstance.post('/auth/verify-email', { email, code });
      // Token is stored in httpOnly cookies after confirmation
      console.log('[Auth] Email verified. Token stored in secure httpOnly cookie.');
    } catch (error: unknown) {
      // Extract error message from backend response if available
      if (error && typeof error === 'object' && 'response' in error) {
        const err = error as { response?: { data?: { message?: string; detail?: string; error?: string } } };
        const message = err.response?.data?.message || 
                       err.response?.data?.detail || 
                       err.response?.data?.error || 
                       'Email verification failed';
        throw new Error(message);
      }
      throw error;
    }
  },

  resendVerification: async (email: string): Promise<void> => {
    await axiosInstance.post('/auth/resend-verification', { email });
  },

  resetPassword: async (login: string): Promise<void> => {
    try {
      await axiosInstance.post('/auth/reset-password', { login });
    } catch (error: unknown) {
      // Extract error message from backend response if available
      if (error && typeof error === 'object' && 'response' in error) {
        const err = error as { response?: { data?: { message?: string; detail?: string; error?: string } } };
        const message = err.response?.data?.message || 
                       err.response?.data?.detail || 
                       err.response?.data?.error || 
                       'Failed to send reset email';
        throw new Error(message);
      }
      throw error;
    }
  },

  verifyResetToken: async (email: string, code: string, password: string): Promise<void> => {
    try {
      await axiosInstance.post('/auth/verify-reset-token', { email, code, password });
      // Token is stored in httpOnly cookies after successful reset
      console.log('[Auth] Password reset successful. Token stored in secure httpOnly cookie.');
    } catch (error: unknown) {
      // Extract error message from backend response if available
      if (error && typeof error === 'object' && 'response' in error) {
        const err = error as { response?: { data?: { message?: string; detail?: string; error?: string } } };
        const message = err.response?.data?.message || 
                       err.response?.data?.detail || 
                       err.response?.data?.error || 
                       'Password reset failed';
        throw new Error(message);
      }
      throw error;
    }
  },

  refresh: async (): Promise<void> => {
    try {
      await axiosInstance.post('/auth/refresh');
      console.log('[Auth] Token refreshed successfully');
    } catch (error) {
      console.error('[Auth] Failed to refresh token:', error);
      throw error;
    }
  },

  logout: async (): Promise<void> => {
    try {
      await axiosInstance.post('/auth/logout');
      console.log('[Auth] Logout successful');
    } catch (error: unknown) {
      // If 401, try to refresh token first
      if (error && typeof error === 'object' && 'response' in error) {
        const err = error as { response?: { status?: number } };
        if (err.response?.status === 401) {
          try {
            console.log('[Auth] Token expired, attempting refresh...');
            await authService.refresh();
            // Retry logout after refresh
            await axiosInstance.post('/auth/logout');
            console.log('[Auth] Logout successful after token refresh');
          } catch (refreshError) {
            console.error('[Auth] Failed to refresh token, logging out locally:', refreshError);
          }
        } else {
          console.error('[Auth] Logout API error:', error);
        }
      }
    } finally {
      // Always remove token and clear all auth-related data
      authService.removeToken();
      // Also remove demo mode flag if it exists
      if (typeof window !== 'undefined') {
        localStorage.removeItem('demo-mode');
      }
    }
  },

  updateProfile: async (data: { email?: string; username?: string; password?: string }): Promise<void> => {
    await axiosInstance.put('/users/me/update', data);
  },

  getCurrentUser: async (): Promise<UserProfile> => {
    const response = await axiosInstance.get<{ account: User; created_at: string; preferences: unknown }>('/users/me');
    return {
      ...response.data.account,
      created_at: response.data.created_at,
      preferences: response.data.preferences as UserProfile['preferences'],
    };
  },

  // Claim all guest chats and transfer them to the authenticated user
  claimGuestChats: async (): Promise<void> => {
    try {
      // Get all guest sessions first
      const sessionsResponse = await sessionsApi.listSessions();
      const guestChats = sessionsResponse.chats;

      if (guestChats.length === 0) {
        console.log('[Auth] No guest chats to claim');
        return;
      }

      console.log(`[Auth] Claiming ${guestChats.length} guest chat(s)...`);

      // Claim each guest chat
      for (const chat of guestChats) {
        try {
          await sessionsApi.claimSession(chat.session_id);
          console.log(`[Auth] Claimed chat: ${chat.session_id}`);
        } catch (err) {
          console.error(`[Auth] Failed to claim chat ${chat.session_id}:`, err);
        }
      }

      // Clear the guest session cookie
      try {
        await sessionsApi.clearGuestSession();
        console.log('[Auth] Guest session cleared');
      } catch (err) {
        console.error('[Auth] Failed to clear guest session:', err);
      }
    } catch (err) {
      console.error('[Auth] Failed to claim guest chats:', err);
      throw err;
    }
  },
};

