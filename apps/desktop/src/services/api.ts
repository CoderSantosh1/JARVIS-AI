const API_BASE = (import.meta as unknown as { env?: Record<string, string> }).env?.VITE_API_URL || 'http://127.0.0.1:8000';
const WS_BASE = (import.meta as unknown as { env?: Record<string, string> }).env?.VITE_WS_URL || 'ws://127.0.0.1:8000/ws';

export const API_URL = API_BASE;
export const WS_URL = WS_BASE;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const jarvisApi = {
  getHealth: () => request<import('../types/jarvis').SystemHealth>('/api/system/health'),
  getTools: () => request<Array<{ name: string; category: string; description: string }>>('/api/system/tools'),

  sendChat: (message: string, conversationId?: string | null, speakResponse = false) =>
    request<{
      conversation_id: string;
      reply: string;
      language: string;
      task?: import('../types/jarvis').TaskItem | null;
      ollama_used: boolean;
      fallback_note?: string | null;
    }>('/api/chat', {
      method: 'POST',
      body: JSON.stringify({
        message,
        conversation_id: conversationId || null,
        execute_tools: true,
        speak_response: speakResponse,
      }),
    }),

  listConversations: () => request<import('../types/jarvis').ConversationSummary[]>('/api/chat/conversations'),
  getConversation: (id: string) => request<import('../types/jarvis').ChatMessage[]>(`/api/chat/conversations/${id}`),
  deleteConversation: (id: string) => request<{ ok: boolean }>(`/api/chat/conversations/${id}`, { method: 'DELETE' }),
  clearConversations: () => request<{ ok: boolean }>('/api/chat/conversations', { method: 'DELETE' }),

  listTasks: () => request<import('../types/jarvis').TaskItem[]>('/api/tasks'),
  getTaskLogs: (id: string) => request<Array<{ id: number; level: string; message: string; created_at: string }>>(`/api/tasks/${id}/logs`),
  cancelTask: (id: string) => request<import('../types/jarvis').TaskItem>(`/api/tasks/${id}/cancel`, { method: 'POST' }),
  pauseTask: (id: string) => request<import('../types/jarvis').TaskItem>(`/api/tasks/${id}/pause`, { method: 'POST' }),
  confirmTask: (id: string, approved: boolean) =>
    request<import('../types/jarvis').TaskItem>(`/api/tasks/${id}/confirm`, {
      method: 'POST',
      body: JSON.stringify({ approved }),
    }),

  getVoiceStatus: () => request<Record<string, any>>('/api/voice/status'),
  updateVoiceSettings: (payload: Record<string, unknown>) =>
    request('/api/voice/settings', { method: 'PUT', body: JSON.stringify(payload) }),
  startPtt: () => request<{ ok: boolean; error?: string }>('/api/voice/ptt/start', { method: 'POST' }),
  stopPtt: () => request<{ ok: boolean; text?: string; error?: string; needs_download?: boolean }>('/api/voice/ptt/stop', { method: 'POST' }),
  startWakeWord: (wakePhrase?: string) =>
    request<{ ok: boolean; error?: string; needs_download?: boolean; greeting?: string }>(
      wakePhrase ? `/api/voice/wake-word/start?wake_phrase=${encodeURIComponent(wakePhrase)}` : '/api/voice/wake-word/start',
      { method: 'POST' }
    ),
  stopWakeWord: () => request<{ ok: boolean }>('/api/voice/wake-word/stop', { method: 'POST' }),
  toggleMute: (muted: boolean) => request<{ ok: boolean }>(`/api/voice/mute?muted=${muted}`, { method: 'POST' }),
  speakText: (text: string, language = 'en') =>
    request<{ ok: boolean; error?: string; note?: string }>('/api/voice/speak', {
      method: 'POST',
      body: JSON.stringify({ text, language }),
    }),
  stopSpeaking: () => request('/api/voice/stop-speaking', { method: 'POST' }),
  downloadVoiceModel: (kind: string, model_id: string, consent = true) =>
    request<{ ok: boolean; message?: string; error?: string }>('/api/voice/models/download', {
      method: 'POST',
      body: JSON.stringify({ kind, model_id, consent }),
    }),

  getBrowserState: () => request<{ active: boolean; url?: string; title?: string; last_screenshot?: string }>('/api/browser/state'),
  startBrowser: (headless = false) => request(`/api/browser/start?headless=${headless}`, { method: 'POST' }),
  navigateBrowser: (url: string) => request('/api/browser/navigate', { method: 'POST', body: JSON.stringify({ url }) }),
  screenshotBrowser: () => request<{ ok: boolean; url: string; filename: string }>('/api/browser/screenshot', { method: 'POST' }),
  clickBrowser: (selector: string) => request('/api/browser/click', { method: 'POST', body: JSON.stringify({ selector }) }),
  typeBrowser: (selector: string, text: string) => request('/api/browser/type', { method: 'POST', body: JSON.stringify({ selector, text }) }),
  scrollBrowser: (direction: string, amount = 500) => request('/api/browser/scroll', { method: 'POST', body: JSON.stringify({ direction, amount }) }),
  closeBrowser: () => request('/api/browser/close', { method: 'POST' }),

  getDesktopState: () => request<{ screen: Record<string, any>; running_applications: Array<{ pid: number; name: string }> }>('/api/desktop/state'),
  captureDesktopScreenshot: () => request<{ ok: boolean; url: string; filename: string; width: number; height: number }>('/api/desktop/screenshot', { method: 'POST' }),
  listScreenshots: () => request<Array<{ filename: string; url: string; size_bytes: number }>>('/api/desktop/screenshots'),
  openApp: (name: string) => request<{ ok: boolean; message?: string; error?: string }>('/api/desktop/open-app', { method: 'POST', body: JSON.stringify({ name }) }),
  closeApp: (name: string) => request<{ ok: boolean; message?: string; error?: string }>('/api/desktop/close-app', { method: 'POST' }),
  emergencyStop: () => request<{ ok: boolean; cancelled_tasks: string[] }>('/api/desktop/emergency-stop', { method: 'POST' }),

  listProjects: () => request<Array<Record<string, any>>>('/api/projects'),
  createProject: (payload: Record<string, unknown>) => request('/api/projects', { method: 'POST', body: JSON.stringify(payload) }),
  deleteProject: (id: number) => request(`/api/projects/${id}`, { method: 'DELETE' }),
  getProjectFiles: (id: number, subpath = '') => request<{ ok: boolean; entries: Array<Record<string, any>> }>(`/api/projects/${id}/files?subpath=${encodeURIComponent(subpath)}`),
  readProjectFile: (id: number, relative_path: string) => request<{ ok: boolean; content: string }>(`/api/projects/${id}/file?relative_path=${encodeURIComponent(relative_path)}`),
  runProjectCommand: (id: number, command?: string) => request<{ ok: boolean; process_id?: string; error?: string }>(`/api/projects/${id}/run`, { method: 'POST', body: JSON.stringify({ command }) }),
  getProjectTerminal: (id: number, processId: string) => request<{ ok: boolean; running: boolean; output: string[] }>(`/api/projects/${id}/terminal/${processId}`),
  checkProjectServer: (id: number, port = 3000) => request<{ ok: boolean; port_open: boolean; processes: Array<Record<string, any>> }>(`/api/projects/${id}/server?port=${port}`),

  getSettings: () => request<Record<string, string>>('/api/settings'),
  updateSettings: (settings: Record<string, string>) => request('/api/settings', { method: 'PUT', body: JSON.stringify({ settings }) }),
  getOllamaStatus: () => request<Record<string, any>>('/api/settings/ollama/status'),
  testOllama: (base_url?: string, model?: string) => request<{ ok: boolean; message: string }>('/api/settings/ollama/test', { method: 'POST', body: JSON.stringify({ base_url, model }) }),
  listApprovedApps: () => request<Array<Record<string, any>>>('/api/settings/applications'),
  upsertApprovedApp: (payload: Record<string, unknown>) => request('/api/settings/applications', { method: 'POST', body: JSON.stringify(payload) }),

  listPermissions: () => request<Array<{ id: number; action_name: string; level: 'auto' | 'confirm' | 'blocked'; description: string }>>('/api/permissions'),
  updatePermission: (actionName: string, level: 'auto' | 'confirm' | 'blocked') =>
    request(`/api/permissions/${actionName}`, { method: 'PUT', body: JSON.stringify({ level }) }),
};
