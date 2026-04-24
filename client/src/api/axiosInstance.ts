import axios from "axios";
import { authService } from "../services/authService";

// Determine the base URL based on current protocol
const getBaseURL = () => {
  if (typeof window === 'undefined') {
    return '/';
  }
  return window.location.origin;
};

export const axiosInstance = axios.create({
  baseURL: getBaseURL(),
  withCredentials: true,
});

// Cookies are automatically sent with withCredentials: true
// No need to manually add Authorization header
axiosInstance.interceptors.request.use((config) => {
  console.log('[API Request]', config.method?.toUpperCase(), config.url);
  return config;
});

// Handle token refresh on 401
axiosInstance.interceptors.response.use(
  (response) => {
    console.log('[API Response]', response.status, response.config.url);
    return response;
  },
  async (error) => {
    const status = error.response?.status;
    const url = error.config?.url;
    const message = error.message;
    const errorData = error.response?.data;

    console.warn('[API Error]', status, url, message);
    if (errorData) {
      console.warn('[API Error Details]', errorData);
    }

    const originalRequest = error.config;

    // Only try to refresh token for 401 errors on authenticated requests
    // Don't refresh for login/register endpoints or if user is not authenticated
    const isAuthEndpoint = url?.includes('/auth/login') || 
                          url?.includes('/auth/register') || 
                          url?.includes('/auth/confirm') ||
                          url?.includes('/auth/refresh');
    
    const isAuthenticated = authService.isAuthenticated();

    if (error.response?.status === 401 && !originalRequest._retry && !isAuthEndpoint && isAuthenticated) {
      originalRequest._retry = true;
      try {
        const response = await axiosInstance.post('/auth/refresh');
        const newToken = response.data.access_token;
        authService.setToken(newToken);
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return axiosInstance(originalRequest);
      } catch (refreshError) {
        authService.removeToken();
        window.location.reload();
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);
