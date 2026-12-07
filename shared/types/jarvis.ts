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

export type TaskStatus =
  | 'pending'
  | 'running'
  | 'paused'
  | 'awaiting_confirmation'
  | 'completed'
  | 'failed'
  | 'cancelled';

export interface PlanStep {
  step_index: number;
  tool: string;
  arguments: Record<string, unknown>;
  description?: string;
  requires_confirmation?: boolean;
}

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
  status: TaskStatus;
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

export interface RegisteredProject {
  id: number;
  name: string;
  path: string;
  stack: string;
  dev_command: string;
  description?: string | null;
  created_at: string;
}

export interface ApprovedApplication {
  id: number;
  name: string;
  aliases: string[];
  executable_path: string;
  launch_args?: string | null;
  category: string;
  enabled: boolean;
}

export interface SystemHealth {
  backend_connected: boolean;
  ollama_installed: boolean;
  ollama_running: boolean;
  selected_model: string;
  model_available: boolean;
  available_models: string[];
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
  event:
    | 'connection_established'
    | 'voice_listening'
    | 'voice_transcribed'
    | 'agent_thinking'
    | 'task_created'
    | 'task_started'
    | 'task_progress'
    | 'tool_started'
    | 'tool_completed'
    | 'tool_failed'
    | 'confirmation_required'
    | 'task_cancelled'
    | 'task_completed'
    | 'agent_speaking'
    | 'system_health'
    | 'emergency_stop';
  timestamp: string;
  data: Record<string, unknown>;
}
