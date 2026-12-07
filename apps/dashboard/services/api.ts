export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
export const WS_URL =
  process.env.NEXT_PUBLIC_WS_URL || 'ws://127.0.0.1:8000/ws';

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    throw new Error((await res.text()) || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const dashboardApi = {
  getHealth: () => apiFetch<import('../types/jarvis').SystemHealth>('/api/system/health'),
  listTasks: () => apiFetch<import('../types/jarvis').TaskItem[]>('/api/tasks'),
  getTaskLogs: (id: string) =>
    apiFetch<Array<{ id: number; level: string; message: string; created_at: string }>>(`/api/tasks/${id}/logs`),
  cancelTask: (id: string) => apiFetch(`/api/tasks/${id}/cancel`, { method: 'POST' }),
  confirmTask: (id: string, approved: boolean) =>
    apiFetch(`/api/tasks/${id}/confirm`, { method: 'POST', body: JSON.stringify({ approved }) }),
  sendChat: (message: string, conversation_id?: string | null) =>
    apiFetch<{
      conversation_id: string;
      reply: string;
      task?: import('../types/jarvis').TaskItem | null;
      fallback_note?: string | null;
    }>('/api/chat', {
      method: 'POST',
      body: JSON.stringify({ message, conversation_id: conversation_id || null, execute_tools: true }),
    }),
  listConversations: () =>
    apiFetch<Array<{ id: string; title: string; updated_at: string; message_count: number }>>('/api/chat/conversations'),
  getConversation: (id: string) =>
    apiFetch<Array<{ id: number; role: string; content: string; created_at: string }>>(`/api/chat/conversations/${id}`),
  deleteConversation: (id: string) =>
    apiFetch(`/api/chat/conversations/${id}`, { method: 'DELETE' }),
  getVoiceStatus: () => apiFetch<Record<string, any>>('/api/voice/status'),
  startPtt: () => apiFetch<{ ok: boolean; error?: string }>('/api/voice/ptt/start', { method: 'POST' }),
  stopPtt: () => apiFetch<{ ok: boolean; text?: string; error?: string }>('/api/voice/ptt/stop', { method: 'POST' }),
  startWakeWord: () => apiFetch<{ ok: boolean; error?: string }>('/api/voice/wake-word/start', { method: 'POST' }),
  stopWakeWord: () => apiFetch<{ ok: boolean }>('/api/voice/wake-word/stop', { method: 'POST' }),
  listProjects: () => apiFetch<Array<Record<string, any>>>('/api/projects'),
  createProject: (payload: Record<string, unknown>) =>
    apiFetch('/api/projects', { method: 'POST', body: JSON.stringify(payload) }),
  runProject: (id: number) => apiFetch<{ ok: boolean; process_id?: string }>(`/api/projects/${id}/run`, { method: 'POST', body: '{}' }),
  getSettings: () => apiFetch<Record<string, string>>('/api/settings'),
  updateSettings: (settings: Record<string, string>) =>
    apiFetch('/api/settings', { method: 'PUT', body: JSON.stringify({ settings }) }),
  testOllama: (base_url?: string, model?: string) =>
    apiFetch<{ ok: boolean; message: string }>('/api/settings/ollama/test', {
      method: 'POST',
      body: JSON.stringify({ base_url, model }),
    }),
  listPermissions: () =>
    apiFetch<Array<{ id: number; action_name: string; level: 'auto' | 'confirm' | 'blocked'; description: string }>>('/api/permissions'),
  updatePermission: (action: string, level: 'auto' | 'confirm' | 'blocked') =>
    apiFetch(`/api/permissions/${action}`, { method: 'PUT', body: JSON.stringify({ level }) }),
  emergencyStop: () => apiFetch('/api/desktop/emergency-stop', { method: 'POST' }),
};
