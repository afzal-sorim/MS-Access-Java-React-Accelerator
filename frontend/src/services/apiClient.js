import axios from 'axios';

// Single configurable API base (set VITE_API_BASE_URL, or legacy VITE_API_BASE, at build time).
// Every generated Spring controller is mounted under /api.
const API_BASE =
  import.meta.env?.VITE_API_BASE_URL || import.meta.env?.VITE_API_BASE || '/api';

const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    'X-User-Login': 'dev-admin',
  },
});

// Request interceptor — add auth token if available
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor — normalize errors
apiClient.interceptors.response.use(
  (response) => {
    // If the server returns an HTML page (like a dev server SPA fallback), reject it so it falls back to mock data
    if (typeof response.data === 'string' && response.data.trim().startsWith('<')) {
      return Promise.reject(new ApiError('Received HTML instead of JSON from API', response.status || 500));
    }
    return response.data;
  },
  (error) => {
    const message =
      error.response?.data?.message || error.message || 'An unexpected error occurred';
    const status = error.response?.status || 0;
    const apiError = new ApiError(message, status);
    apiError.errors = error.response?.data?.errors || null;
    return Promise.reject(apiError);
  },
);

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

export default apiClient;
