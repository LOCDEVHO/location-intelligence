import axios from 'axios';

type ServerErrorHandler = (fromPath: string) => void;
let serverErrorHandler: ServerErrorHandler | null = null;

export const registerServerErrorHandler = (handler: ServerErrorHandler) => {
  serverErrorHandler = handler;
};

const apiClient = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;

    // 1. Penanganan 401 Unauthorized -> Auto-refresh token atau redirect ke /login
    if (
      status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes('/auth/login/')
    ) {
      originalRequest._retry = true;
      const refresh = localStorage.getItem('refresh_token');
      if (refresh) {
        try {
          const { data } = await axios.post('/api/v1/auth/refresh/', { refresh });
          localStorage.setItem('access_token', data.access);
          if (data.refresh) {
            localStorage.setItem('refresh_token', data.refresh);
          }
          originalRequest.headers.Authorization = `Bearer ${data.access}`;
          return apiClient(originalRequest);
        } catch {
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          if (window.location.pathname !== '/login') {
            window.location.href = '/login';
          }
          return Promise.reject(error);
        }
      } else {
        localStorage.removeItem('access_token');
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    }

    // 1b. Auto-retry 1x khusus request GET saat cold-start timeout / HTTP >= 500
    const isGet = (originalRequest?.method || '').toLowerCase() === 'get';
    const isTransientServerOrTimeout =
      (typeof status === 'number' && status >= 500) ||
      (!error.response && error.code === 'ECONNABORTED');

    if (
      originalRequest &&
      isGet &&
      isTransientServerOrTimeout &&
      !originalRequest._retriedOnce &&
      !originalRequest.url?.includes('/auth/login/')
    ) {
      originalRequest._retriedOnce = true;
      await new Promise((resolve) => setTimeout(resolve, 600));
      return apiClient.request(originalRequest);
    }

    // 2. Penanganan HTTP >= 500 (500, 502, 503, 504 Gateway Timeout) atau Network Timeout
    const isServerOrGatewayError =
      (typeof status === 'number' && status >= 500) ||
      (!error.response && error.code === 'ECONNABORTED');

    const skipGlobalErrorRedirect = Boolean(
      (originalRequest as { skipErrorRedirect?: boolean } | undefined)?.skipErrorRedirect
    );

    if (
      isServerOrGatewayError &&
      !skipGlobalErrorRedirect &&
      !originalRequest?.url?.includes('/auth/login/') &&
      window.location.pathname !== '/500' &&
      window.location.pathname !== '/login'
    ) {
      const currentPath = `${window.location.pathname}${window.location.search}`;
      const hasToken = Boolean(localStorage.getItem('access_token'));
      if (!hasToken) {
        window.location.href = '/login';
      } else if (serverErrorHandler) {
        serverErrorHandler(currentPath);
      } else {
        window.location.href = '/500';
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;
