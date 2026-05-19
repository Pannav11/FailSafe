import axios from 'axios';

const API_BASE = '/api/v1';

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 — try refresh or logout
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ── Auth ────────────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  me: () => api.get('/auth/me'),
};

// ── Students ────────────────────────────────────────────
export const studentsAPI = {
  list: (params) => api.get('/students', { params }),
  get: (id) => api.get(`/students/${id}`),
  update: (id, data) => api.put(`/students/${id}`, data),
  delete: (id) => api.delete(`/students/${id}`),
  clearAll: () => api.delete('/students/clear-all'),
  upload: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/students/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// ── Predictions ─────────────────────────────────────────
export const predictionsAPI = {
  run: (studentIds) => api.post('/predictions/run', { student_ids: studentIds }),
  get: (studentId) => api.get(`/predictions/${studentId}`),
  history: (studentId) => api.get(`/predictions/${studentId}/history`),
};

// ── Interventions ───────────────────────────────────────
export const interventionsAPI = {
  list: (status) => api.get('/interventions', { params: status ? { status } : {} }),
  stats: () => api.get('/interventions/stats'),
  forStudent: (studentId) => api.get(`/interventions/student/${studentId}`),
  apply: (id) => api.put(`/interventions/${id}/apply`),
  complete: (id) => api.put(`/interventions/${id}/complete`),
  dismiss: (id) => api.put(`/interventions/${id}/dismiss`),
};

// ── Dashboard ───────────────────────────────────────────
export const dashboardAPI = {
  overview: () => api.get('/dashboard/overview'),
  riskDistribution: () => api.get('/dashboard/risk-distribution'),
  topRiskFactors: () => api.get('/dashboard/top-risk-factors'),
  interventionStats: () => api.get('/dashboard/intervention-stats'),
};

export default api;
