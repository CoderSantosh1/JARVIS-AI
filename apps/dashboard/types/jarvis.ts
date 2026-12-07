export type JarvisTab =
  | 'overview'
  | 'chat'
  | 'voice'
  | 'tasks'
  | 'projects'
  | 'history'
  | 'settings'
  | 'permissions';

export type AgentState =
  | 'idle'
  | 'listening'
  | 'thinking'
  | 'speaking'
  | 'executing'
  | 'awaiting_confirmation'
  | 'error';

export interface SystemHealth {
  backend_connected: boolean;
  ollama_installed: boolean;
  ollama_running: boolean;
  selected_model: string;
  model_available: boolean;
  available_models: string[];
  ollama_error?: string | null;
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

export interface TaskStepItem {
  id: number;
  step_index: number;
  tool_name: string;
  arguments: Record<string, unknown>;
  status: string;
  permission_level: 'auto' | 'confirm' | 'blocked';
  result?: Record<string, unknown> | null;
  verified: boolean;
  verification_note?: string | null;
  error?: string | null;
}

export interface TaskItem {
  id: string;
  title: string;
  intent: string;
  user_input: string;
  status: string;
  progress: number;
  current_step: number;
  total_steps: number;
  error?: string | null;
  created_at: string;
  steps: TaskStepItem[];
}

export interface WsEvent {
  event: string;
  timestamp: string;
  data: Record<string, unknown>;
}
