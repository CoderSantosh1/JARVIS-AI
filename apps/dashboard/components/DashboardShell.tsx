'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Activity,
  Brain,
  Check,
  Cpu,
  FolderGit2,
  History,
  LayoutDashboard,
  MessageSquare,
  Mic,
  Play,
  Radio,
  Send,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Square,
  WifiOff,
  X,
} from 'lucide-react';
import { useJarvisDashboard } from '../hooks/useJarvisDashboard';
import { dashboardApi } from '../services/api';
import type { JarvisTab } from '../types/jarvis';

const TABS: Array<{ id: JarvisTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'overview', label: 'Monitor', icon: LayoutDashboard },
  { id: 'chat', label: 'AI Chat', icon: MessageSquare },
  { id: 'voice', label: 'Voice', icon: Mic },
  { id: 'tasks', label: 'Tasks & Logs', icon: Activity },
  { id: 'projects', label: 'Projects', icon: FolderGit2 },
  { id: 'history', label: 'History', icon: History },
  { id: 'permissions', label: 'Permissions', icon: ShieldCheck },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export function DashboardShell() {
  const { health, tasks, events, wsConnected, agentState, setAgentState, refresh } =
    useJarvisDashboard();
  const [tab, setTab] = useState<JarvisTab>('overview');

  // Chat state
  const [convId, setConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Array<{ id: number; role: string; content: string }>>([]);
  const [chatInput, setChatInput] = useState('');

  // Voice state
  const [voiceStatus, setVoiceStatus] = useState<Record<string, any> | null>(null);

  // Projects state
  const [projects, setProjects] = useState<Array<Record<string, any>>>([]);
  const [projName, setProjName] = useState('');
  const [projPath, setProjPath] = useState('D:\\home\\');

  // History state
  const [convs, setConvs] = useState<Array<{ id: string; title: string; updated_at: string; message_count: number }>>([]);

  // Settings & permissions
  const [settings, setSettings] = useState<Record<string, string>>({});
  const [ollamaTestMsg, setOllamaTestMsg] = useState<string | null>(null);
  const [permissions, setPermissions] = useState<Array<{ id: number; action_name: string; level: 'auto' | 'confirm' | 'blocked'; description: string }>>([]);

  // Task logs
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [taskLogs, setTaskLogs] = useState<Array<{ id: number; level: string; message: string; created_at: string }>>([]);

  useEffect(() => {
    if (!health?.backend_connected) return;
    if (tab === 'voice') dashboardApi.getVoiceStatus().then(setVoiceStatus).catch(() => {});
    if (tab === 'projects') dashboardApi.listProjects().then(setProjects).catch(() => {});
    if (tab === 'history') dashboardApi.listConversations().then(setConvs).catch(() => {});
    if (tab === 'settings') dashboardApi.getSettings().then(setSettings).catch(() => {});
    if (tab === 'permissions') dashboardApi.listPermissions().then(setPermissions).catch(() => {});
  }, [tab, health?.backend_connected]);

  useEffect(() => {
    const tid = selectedTaskId || tasks[0]?.id;
    if (!tid || !health?.backend_connected) return;
    dashboardApi.getTaskLogs(tid).then(setTaskLogs).catch(() => {});
  }, [selectedTaskId, tasks, health?.backend_connected]);

  const sendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    setAgentState('thinking');
    try {
      const res = await dashboardApi.sendChat(chatInput.trim(), convId);
      setConvId(res.conversation_id);
      setMessages(await dashboardApi.getConversation(res.conversation_id));
      setChatInput('');
      refresh();
    } finally {
      setAgentState('idle');
    }
  };

  return (
    <div className="min-h-screen bg-[#090B12] text-slate-100 flex flex-col">
      {/* Header */}
      <header className="border-b border-[#1F2942] bg-[#0D101B]/90 backdrop-blur px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
            <Cpu className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wider text-white">JARVIS AI — WEB DASHBOARD</div>
            <div className="text-xs text-slate-400">
              {health?.backend_connected
                ? `Connected to Local Agent • ${health.selected_model}`
                : 'Local Desktop Backend Disconnected'}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <span
            className={`px-3 py-1 rounded-lg text-xs border flex items-center gap-1.5 ${
              wsConnected
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
            }`}
          >
            <Radio className="h-3.5 w-3.5" />
            {wsConnected ? 'WebSocket Live' : 'Offline'}
          </span>
          <button
            onClick={() => dashboardApi.emergencyStop().then(refresh).catch(() => {})}
            disabled={!health?.backend_connected}
            className="px-3.5 py-1.5 rounded-lg bg-rose-600/20 hover:bg-rose-600/30 disabled:opacity-40 border border-rose-500/40 text-xs font-semibold text-rose-300 flex items-center gap-1.5"
          >
            <ShieldAlert className="h-3.5 w-3.5" /> Emergency Stop
          </button>
        </div>
      </header>

      {/* Disconnected Honest Banner */}
      {!health?.backend_connected && (
        <div className="mx-6 mt-4 p-4 rounded-xl bg-amber-500/10 border border-amber-500/40 text-amber-200 text-xs flex items-center gap-3">
          <WifiOff className="h-5 w-5 shrink-0 text-amber-400" />
          <div>
            <strong>Local Desktop Backend Offline:</strong> This web dashboard requires the local Python FastAPI agent (<code>http://127.0.0.1:8000</code>) to execute computer, browser, or voice actions. Start it with <code>scripts\start.ps1</code>.
          </div>
        </div>
      )}

      {/* Navigation Tabs */}
      <nav className="px-6 pt-4 flex gap-2 flex-wrap border-b border-[#1F2942] pb-3">
        {TABS.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`px-3.5 py-2 rounded-xl text-xs font-medium flex items-center gap-2 border transition ${
                active
                  ? 'bg-gradient-to-r from-blue-600/25 to-violet-600/20 border-blue-500/40 text-white'
                  : 'bg-[#111522] border-[#1F2942] text-slate-400 hover:text-white'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {t.label}
            </button>
          );
        })}
      </nav>

      {/* Main Content */}
      <main className="flex-1 p-6 max-w-7xl w-full mx-auto">
        {tab === 'overview' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2 space-y-4">
              <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-6 flex flex-col items-center">
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 12, repeat: Infinity, ease: 'linear' }}
                  className="w-28 h-28 rounded-full border-2 border-dashed border-blue-500/50 flex items-center justify-center mb-3"
                >
                  <div className="w-20 h-20 rounded-full bg-gradient-to-br from-blue-600/30 to-violet-600/30 border border-blue-400/50 flex items-center justify-center">
                    <Brain className="h-8 w-8 text-blue-300" />
                  </div>
                </motion.div>
                <div className="text-xs font-semibold tracking-widest uppercase text-blue-300 mb-4">
                  Agent State: {agentState}
                </div>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    setTab('chat');
                    sendChat(e);
                  }}
                  className="w-full max-w-xl flex gap-2"
                >
                  <input
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    placeholder="Issue a quick command (Hindi / English / Hinglish)..."
                    className="flex-1 bg-[#090B12] border border-[#1F2942] rounded-xl px-4 py-2.5 text-sm text-white"
                  />
                  <button
                    type="submit"
                    disabled={!health?.backend_connected || !chatInput.trim()}
                    className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-xs font-semibold text-white"
                  >
                    Run
                  </button>
                </form>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
                  <div className="text-xs text-slate-400">CPU Usage</div>
                  <div className="text-xl font-bold text-white mt-1">{health?.cpu_percent ?? '—'}%</div>
                </div>
                <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
                  <div className="text-xs text-slate-400">RAM Used</div>
                  <div className="text-xl font-bold text-white mt-1">
                    {health ? `${health.ram_used_gb} GB` : '—'}
                  </div>
                </div>
                <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
                  <div className="text-xs text-slate-400">Ollama AI</div>
                  <div className="text-sm font-semibold text-white mt-1.5">
                    {health?.ollama_running ? 'Online' : 'Offline'}
                  </div>
                </div>
                <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
                  <div className="text-xs text-slate-400">Browser</div>
                  <div className="text-sm font-semibold text-white mt-1.5">
                    {health?.browser_active ? 'Chromium Active' : 'Standby'}
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-blue-400">
                Live WebSocket Feed
              </div>
              <div className="space-y-1.5 max-h-96 overflow-y-auto">
                {events.map((ev, i) => (
                  <div key={i} className="p-2.5 rounded-lg bg-[#090B12] border border-[#1F2942] text-xs">
                    <div className="text-blue-300 font-medium">{ev.event}</div>
                    <div className="text-[11px] text-slate-400 truncate">
                      {JSON.stringify(ev.data)}
                    </div>
                  </div>
                ))}
                {events.length === 0 && (
                  <p className="text-xs text-slate-500">No live events yet.</p>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === 'chat' && (
          <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 flex flex-col h-[70vh]">
            <div className="flex-1 overflow-y-auto space-y-3 mb-4">
              {messages.map((m) => (
                <div
                  key={m.id}
                  className={`p-3 rounded-xl max-w-2xl text-sm whitespace-pre-wrap ${
                    m.role === 'user'
                      ? 'ml-auto bg-blue-600 text-white'
                      : 'bg-[#090B12] border border-[#1F2942] text-slate-200'
                  }`}
                >
                  {m.content}
                </div>
              ))}
              {messages.length === 0 && (
                <div className="text-xs text-slate-500 text-center py-12">
                  Start chatting with JARVIS in Hindi, English, or Hinglish.
                </div>
              )}
            </div>
            <form onSubmit={sendChat} className="flex gap-2">
              <input
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Type instruction..."
                className="flex-1 bg-[#090B12] border border-[#1F2942] rounded-xl px-4 py-2.5 text-sm text-white"
              />
              <button
                type="submit"
                disabled={!health?.backend_connected}
                className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white text-xs font-semibold flex items-center gap-1.5"
              >
                <Send className="h-3.5 w-3.5" /> Send
              </button>
            </form>
          </div>
        )}

        {tab === 'voice' && (
          <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-4">
            <h2 className="text-base font-semibold text-white">Voice Controls</h2>
            <div className="flex flex-wrap gap-3">
              <button
                onClick={() =>
                  (voiceStatus?.listener?.listening_ptt
                    ? dashboardApi.stopPtt()
                    : dashboardApi.startPtt()
                  ).then(() => dashboardApi.getVoiceStatus().then(setVoiceStatus))
                }
                className="px-4 py-2.5 rounded-xl bg-blue-600 text-xs font-semibold text-white"
              >
                {voiceStatus?.listener?.listening_ptt ? 'Stop Push-to-Talk' : 'Start Push-to-Talk'}
              </button>
              <button
                onClick={() =>
                  (voiceStatus?.listener?.wake_word_active
                    ? dashboardApi.stopWakeWord()
                    : dashboardApi.startWakeWord()
                  ).then(() => dashboardApi.getVoiceStatus().then(setVoiceStatus))
                }
                className="px-4 py-2.5 rounded-xl bg-violet-600/20 border border-violet-500/40 text-xs font-semibold text-violet-200"
              >
                {voiceStatus?.listener?.wake_word_active ? 'Stop Wake Word' : 'Start "Hey Jarvis"'}
              </button>
            </div>
            <pre className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] text-xs text-slate-300 overflow-x-auto">
              {JSON.stringify(voiceStatus?.listener || {}, null, 2)}
            </pre>
          </div>
        )}

        {tab === 'tasks' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4 space-y-2">
              <h2 className="text-sm font-semibold text-white">Tasks</h2>
              {tasks.map((t) => (
                <div
                  key={t.id}
                  onClick={() => setSelectedTaskId(t.id)}
                  className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] cursor-pointer space-y-1.5"
                >
                  <div className="flex justify-between text-xs">
                    <span className="font-semibold text-white">{t.title}</span>
                    <span className="text-blue-300">{t.status}</span>
                  </div>
                  <div className="text-[11px] text-slate-400">{t.user_input}</div>
                  <div className="flex gap-2">
                    {t.status === 'awaiting_confirmation' && (
                      <>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            dashboardApi.confirmTask(t.id, true).then(refresh);
                          }}
                          className="px-2.5 py-1 rounded bg-emerald-600 text-[11px] text-white flex items-center gap-1"
                        >
                          <Check className="h-3 w-3" /> Approve
                        </button>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            dashboardApi.confirmTask(t.id, false).then(refresh);
                          }}
                          className="px-2.5 py-1 rounded bg-rose-600 text-[11px] text-white flex items-center gap-1"
                        >
                          <X className="h-3 w-3" /> Reject
                        </button>
                      </>
                    )}
                    {['running', 'pending'].includes(t.status) && (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          dashboardApi.cancelTask(t.id).then(refresh);
                        }}
                        className="px-2.5 py-1 rounded bg-rose-600/20 text-rose-300 text-[11px] flex items-center gap-1"
                      >
                        <Square className="h-3 w-3" /> Cancel
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
            <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4">
              <h2 className="text-sm font-semibold text-white mb-2">Execution Logs</h2>
              <div className="space-y-1 font-mono text-xs text-slate-300">
                {taskLogs.map((l) => (
                  <div key={l.id}>
                    [{l.level}] {l.message}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === 'projects' && (
          <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-4">
            <div className="flex flex-wrap gap-2">
              <input
                value={projName}
                onChange={(e) => setProjName(e.target.value)}
                placeholder="Project name"
                className="bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-xs text-white"
              />
              <input
                value={projPath}
                onChange={(e) => setProjPath(e.target.value)}
                placeholder="D:\home\Jobsplatform"
                className="flex-1 bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-xs text-white"
              />
              <button
                onClick={() =>
                  dashboardApi
                    .createProject({ name: projName, path: projPath })
                    .then(() => {
                      setProjName('');
                      dashboardApi.listProjects().then(setProjects);
                    })
                }
                className="px-4 py-2 rounded-xl bg-blue-600 text-xs font-semibold text-white"
              >
                Register Project
              </button>
            </div>
            <div className="space-y-2">
              {projects.map((p) => (
                <div
                  key={p.id}
                  className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] flex items-center justify-between text-xs"
                >
                  <div>
                    <div className="font-semibold text-white">{p.name}</div>
                    <div className="text-slate-400">{p.path}</div>
                  </div>
                  <button
                    onClick={() => dashboardApi.runProject(p.id)}
                    className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white flex items-center gap-1"
                  >
                    <Play className="h-3 w-3" /> Start Dev
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === 'history' && (
          <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-2">
            <h2 className="text-sm font-semibold text-white mb-2">Conversation History</h2>
            {convs.map((c) => (
              <div
                key={c.id}
                className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] flex justify-between text-xs"
              >
                <div>
                  <div className="text-white font-medium">{c.title}</div>
                  <div className="text-slate-500">{c.message_count} messages</div>
                </div>
                <button
                  onClick={() => dashboardApi.deleteConversation(c.id).then(() => dashboardApi.listConversations().then(setConvs))}
                  className="text-rose-400"
                >
                  Delete
                </button>
              </div>
            ))}
          </div>
        )}

        {tab === 'permissions' && (
          <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-2">
            <h2 className="text-sm font-semibold text-white mb-2">Permissions</h2>
            {permissions.map((p) => (
              <div
                key={p.id}
                className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] flex items-center justify-between text-xs"
              >
                <div>
                  <div className="font-mono text-white">{p.action_name}</div>
                  <div className="text-slate-400">{p.description}</div>
                </div>
                <select
                  value={p.level}
                  onChange={(e) =>
                    dashboardApi
                      .updatePermission(p.action_name, e.target.value as 'auto' | 'confirm' | 'blocked')
                      .then(() => dashboardApi.listPermissions().then(setPermissions))
                  }
                  className="bg-[#111522] border border-[#1F2942] rounded-lg px-2 py-1 text-white"
                >
                  <option value="auto">auto</option>
                  <option value="confirm">confirm</option>
                  <option value="blocked">blocked</option>
                </select>
              </div>
            ))}
          </div>
        )}

        {tab === 'settings' && (
          <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-4 max-w-2xl">
            <h2 className="text-sm font-semibold text-white">Local AI & System Settings</h2>
            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Ollama URL</label>
                <input
                  value={settings.ollama_base_url || 'http://127.0.0.1:11434'}
                  onChange={(e) => setSettings({ ...settings, ollama_base_url: e.target.value })}
                  className="w-full bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">Ollama Model</label>
                <input
                  value={settings.ollama_model || 'qwen3:4b'}
                  onChange={(e) => setSettings({ ...settings, ollama_model: e.target.value })}
                  className="w-full bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
                />
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => dashboardApi.updateSettings(settings).then(refresh)}
                  className="px-4 py-2 rounded-xl bg-blue-600 text-white font-semibold"
                >
                  Save Settings
                </button>
                <button
                  onClick={() =>
                    dashboardApi
                      .testOllama(settings.ollama_base_url, settings.ollama_model)
                      .then((r) => setOllamaTestMsg(r.message))
                  }
                  className="px-4 py-2 rounded-xl bg-violet-600 text-white font-semibold"
                >
                  Test Ollama
                </button>
              </div>
              {ollamaTestMsg && <div className="text-blue-300">{ollamaTestMsg}</div>}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
