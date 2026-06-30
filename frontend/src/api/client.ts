import axios from 'axios';
import type {
  DashboardData,
  GlobalSettings,
  Monitor,
  NotificationConfig,
  RunCheckResult,
  UserInfo,
} from '../types';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('watchdog_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const authDisabled = localStorage.getItem('watchdog_auth_enabled') === 'false';
    if (error.response?.status === 401 && !authDisabled) {
      localStorage.removeItem('watchdog_token');
      localStorage.removeItem('watchdog_user');
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  },
);

export async function fetchAuthStatus() {
  const { data } = await api.get<import('../types').AuthStatus>('/api/v1/auth/status');
  localStorage.setItem('watchdog_auth_enabled', data.enabled ? 'true' : 'false');
  return data;
}

export async function login(username: string, password: string, plant: string) {
  const { data } = await api.post<{ access_token: string; user: UserInfo }>('/api/v1/auth/login', {
    username,
    password,
    plant,
  });
  return data;
}

export async function fetchMe() {
  const { data } = await api.get<{ user: UserInfo }>('/api/v1/auth/me');
  return data.user;
}

export async function fetchDashboard() {
  const { data } = await api.get<DashboardData>('/api/v1/dashboard');
  return data;
}

export async function fetchMonitors() {
  const { data } = await api.get<Monitor[]>('/api/v1/monitors');
  return data;
}

export async function fetchMonitor(id: number) {
  const { data } = await api.get<Monitor>(`/api/v1/monitors/${id}`);
  return data;
}

export async function createMonitor(payload: Partial<Monitor>) {
  const { data } = await api.post<Monitor>('/api/v1/monitors', payload);
  return data;
}

export async function updateMonitor(id: number, payload: Partial<Monitor>) {
  const { data } = await api.put<Monitor>(`/api/v1/monitors/${id}`, payload);
  return data;
}

export async function deleteMonitor(id: number) {
  await api.delete(`/api/v1/monitors/${id}`);
}

export async function toggleMonitor(id: number, is_enabled: boolean) {
  const { data } = await api.patch<Monitor>(`/api/v1/monitors/${id}/toggle`, { is_enabled });
  return data;
}

export async function runMonitorNow(id: number) {
  const { data } = await api.post<RunCheckResult>(`/api/v1/monitors/${id}/run-now`);
  return data;
}

export async function fetchMonitorHistory(id: number, since_hours = 24) {
  const { data } = await api.get<{ items: import('../types').CheckLog[]; total: number }>(
    `/api/v1/monitors/${id}/history`,
    { params: { since_hours } },
  );
  return data;
}

export async function fetchGlobalSettings() {
  const { data } = await api.get<GlobalSettings>('/api/v1/settings/global');
  return data;
}

export async function updateGlobalSettings(payload: Partial<GlobalSettings>) {
  const { data } = await api.put<GlobalSettings>('/api/v1/settings/global', payload);
  return data;
}

export async function fetchNotificationConfigs() {
  const { data } = await api.get<NotificationConfig[]>('/api/v1/settings/notifications');
  return data;
}

export async function upsertNotificationConfig(payload: Partial<NotificationConfig>) {
  const { data } = await api.put<NotificationConfig>('/api/v1/settings/notifications', payload);
  return data;
}

export async function fetchMonitorNotifications(monitorId: number) {
  const { data } = await api.get<NotificationConfig>(`/api/v1/monitors/${monitorId}/notifications`);
  return data;
}

export async function updateMonitorNotifications(monitorId: number, payload: Partial<NotificationConfig>) {
  const { data } = await api.put<NotificationConfig>(`/api/v1/monitors/${monitorId}/notifications`, {
    ...payload,
    monitor_id: monitorId,
  });
  return data;
}

export async function fetchIncidents(params?: { monitor_id?: number; status?: string }) {
  const { data } = await api.get<{ items: import('../types').Incident[]; total: number }>('/api/v1/incidents', {
    params,
  });
  return data;
}
