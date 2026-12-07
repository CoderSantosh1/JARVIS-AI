export type JarvisAgentState =
  | 'idle'
  | 'listening'
  | 'thinking'
  | 'speaking'
  | 'executing'
  | 'awaiting_confirmation'
  | 'error';

export type ScreenId =
  | 'dashboard'
  | 'chat'
  | 'voice'
  | 'browser'
  | 'desktop'
  | 'tasks'
  | 'projects'
  | 'history'
  | 'settings'
  | 'permissions';

export type PermissionLevel = 'auto' | 'confirm' | 'blocked';

export interface TaskStepItem {
  id: number;
  step_index: number;
  tool_name: string;
  arguments: Record<string, unknown>;
  status: string;
  permission_level: PermissionLevel;
  result?: Record<string, unknown> | null;
  verified: boolean;
  verification_note?: string | null;
  error?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
}

export interface TaskItem {
  id: string;
  conversation_id?: string | null;
  title: string;
  intent: string;
  user_input: string;
  status: string;
  progress: number;
  current_step: number;
  total_steps: number;
  error?: string | null;
  summary?: string | null;
  created_at: string;
  updated_at: string;
  completed_at?: string | null;
  steps: TaskStepItem[];
}

export interface ChatMessage {
  id: number;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  language?: string | null;
  task_id?: string | null;
  created_at: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface SystemHealth {
  backend_connected: boolean;
  ollama_installed: boolean;
  ollama_running: boolean;
  selected_model: string;
  model_available: boolean;
  available_models: string[];
  ollama_error?: string | null;
  ollama_instructions?: Record<string, string>;
  microphone_available: boolean;
  microphone_status: string;
  wake_word_active: boolean;
  browser_active: boolean;
  browser_url?: string | null;
  cpu_percent: number;
  ram_total_gb: number;
  ram_used_gb: number;
  ram_percent: number;
  gpu_name?: string | null;
  active_task_id?: string | null;
  active_task_title?: string | null;
  running_applications: Array<{ pid: number; name: string }>;
}

export interface WsEvent {
  event: string;
  timestamp: string;
  data: Record<string, unknown>;
}
