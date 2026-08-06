import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle responses
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth endpoints
export const authAPI = {
  signup: (email, password) =>
    api.post('/auth/signup', { email, password }),
  login: (email, password) =>
    api.post('/auth/login', { email, password }),
  verifyEmail: (token) =>
    api.post('/auth/verify-email', { token }),
  getCurrentUser: () =>
    api.get('/auth/me'),
};

// Sessions endpoints
export const sessionsAPI = {
  create: (sessionName, requiresApproval) =>
    api.post('/sessions/create', {
      session_name: sessionName,
      requires_approval: requiresApproval,
    }),
  join: (sessionCode) =>
    api.post('/sessions/join', { session_code: sessionCode }),
  getSession: (sessionId) =>
    api.get(`/sessions/${sessionId}`),
  getPendingApprovals: (sessionId) =>
    api.get(`/sessions/${sessionId}/pending-approvals`),
  approveMember: (sessionId, memberId) =>
    api.post(`/sessions/${sessionId}/approve-member/${memberId}`),
  banMember: (sessionId, memberId) =>
    api.post(`/sessions/${sessionId}/ban-member/${memberId}`),
};

// Forms endpoints
export const formsAPI = {
  submit: (sessionId, formData) =>
    api.post('/forms/submit', {
      session_id: sessionId,
      ...formData,
    }),
  getMyResponse: (sessionId) =>
    api.get(`/forms/my-response/${sessionId}`),
  update: (formId, formData) =>
    api.put(`/forms/update/${formId}`, formData),
};

// Responses endpoints
export const responsesAPI = {
  browseResponses: (sessionId, ageRange = null) =>
    api.get(`/responses/session/${sessionId}`, {
      params: { age_range: ageRange },
    }),
  getPreview: (formId) =>
    api.get(`/responses/${formId}/preview`),
  search: (sessionId, filters) =>
    api.get(`/responses/session/${sessionId}/search`, { params: filters }),
};

// Giftees endpoints
export const gifteesAPI = {
  claim: (sessionId, recipientAccountId) =>
    api.post('/giftees/claim', {
      session_id: sessionId,
      recipient_account_id: recipientAccountId,
    }),
  verify2FA: (token) =>
    api.post('/giftees/verify-2fa', { token }),
  getMyAssignments: (sessionId) =>
    api.get(`/giftees/session/${sessionId}/my-assignments`),
};

export default api;