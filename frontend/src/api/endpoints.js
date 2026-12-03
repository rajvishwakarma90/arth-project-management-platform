/*
 * Every backend endpoint in ONE file.
 *
 * Each function returns the "data" part of our standard response
 *   { success, message, data }
 * so pages can simply write:   const project = await projectsApi.get(5);
 */
import api from "./client";

const unwrap = (response) => response.data.data;

export const authApi = {
  register: (body) => api.post("/api/auth/register", body).then(unwrap),
  login: (body) => api.post("/api/auth/login", body).then(unwrap),
  logout: () => api.post("/api/auth/logout").then(unwrap),
  me: () => api.get("/api/auth/me").then(unwrap),
};

export const projectsApi = {
  list: (params) => api.get("/api/projects", { params }).then(unwrap),
  get: (id) => api.get(`/api/projects/${id}`).then(unwrap),
  create: (body) => api.post("/api/projects", body).then(unwrap),
  update: (id, body) => api.put(`/api/projects/${id}`, body).then(unwrap),
  remove: (id) => api.delete(`/api/projects/${id}`).then(unwrap),
};

export const membersApi = {
  list: (projectId) => api.get(`/api/projects/${projectId}/members`).then(unwrap),
  add: (projectId, email) => api.post(`/api/projects/${projectId}/members`, { email }).then(unwrap),
  remove: (projectId, userId) => api.delete(`/api/projects/${projectId}/members/${userId}`).then(unwrap),
};

export const tasksApi = {
  list: (params) => api.get("/api/tasks", { params }).then(unwrap),
  listForProject: (projectId, params) => api.get(`/api/projects/${projectId}/tasks`, { params }).then(unwrap),
  get: (id) => api.get(`/api/tasks/${id}`).then(unwrap),
  create: (projectId, body) => api.post(`/api/projects/${projectId}/tasks`, body).then(unwrap),
  update: (id, body) => api.put(`/api/tasks/${id}`, body).then(unwrap),
  updateStatus: (id, status) => api.patch(`/api/tasks/${id}/status`, { status }).then(unwrap),
  remove: (id) => api.delete(`/api/tasks/${id}`).then(unwrap),
};

export const documentsApi = {
  list: (projectId) => api.get(`/api/projects/${projectId}/documents`).then(unwrap),
  add: (projectId, data) => api.post(`/api/projects/${projectId}/documents`, data).then(unwrap),
  remove: (projectId, documentId) => api.delete(`/api/projects/${projectId}/documents/${documentId}`).then(unwrap),
};

// Activity log - read only (entries are written by the backend itself)
export const activityApi = {
  listForProject: (projectId, params) => api.get(`/api/projects/${projectId}/activity`, { params }).then(unwrap),
  listMine: (params) => api.get("/api/activity", { params }).then(unwrap),
};

export const dashboardApi = {
  stats: () => api.get("/api/dashboard/stats").then(unwrap),
};

export const notificationsApi = {
  list: (params) => api.get("/api/notifications", { params }).then(unwrap),
  unreadCount: () => api.get("/api/notifications/unread-count").then(unwrap),
  markRead: (id) => api.patch(`/api/notifications/${id}/read`).then(unwrap),
  markAllRead: () => api.patch("/api/notifications/read-all").then(unwrap),
};
