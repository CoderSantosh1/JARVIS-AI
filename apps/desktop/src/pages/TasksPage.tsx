import React, { useEffect, useState } from 'react';
import { Check, CheckCircle2, Clock, Pause, Play, Square, X, XCircle } from 'lucide-react';
import { jarvisApi } from '../services/api';
import type { TaskItem } from '../types/jarvis';

interface TasksPageProps {
  tasks: TaskItem[];
  onRefresh: () => void;
}

export const TasksPage: React.FC<TasksPageProps> = ({ tasks, onRefresh }) => {
  const [selectedId, setSelectedId] = useState<string | null>(tasks[0]?.id || null);
  const [logs, setLogs] = useState<Array<{ id: number; level: string; message: string; created_at: string }>>([]);

  const selected = tasks.find((t) => t.id === selectedId) || tasks[0] || null;

  useEffect(() => {
    if (!selected) return;
    jarvisApi.getTaskLogs(selected.id).then(setLogs).catch(() => {});
  }, [selected?.id, selected?.updated_at]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 h-[calc(100vh-8rem)]">
      <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4 overflow-y-auto space-y-2">
        <h2 className="text-sm font-semibold text-white mb-2">Task Execution Queue ({tasks.length})</h2>
        {tasks.map((t) => (
          <button
            key={t.id}
            onClick={() => setSelectedId(t.id)}
            className={`w-full text-left p-3 rounded-xl border transition ${
              selected?.id === t.id
                ? 'bg-blue-600/15 border-blue-500/40'
                : 'bg-[#090B12] border-[#1F2942] hover:border-slate-600'
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-white truncate">{t.title}</span>
              <span
                className={`text-[10px] px-2 py-0.5 rounded-full ${
                  t.status === 'completed'
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : t.status === 'awaiting_confirmation'
                    ? 'bg-amber-500/20 text-amber-300'
                    : t.status === 'failed'
                    ? 'bg-rose-500/20 text-rose-300'
                    : 'bg-blue-500/20 text-blue-300'
                }`}
              >
                {t.status}
              </span>
            </div>
            <div className="text-[11px] text-slate-400 truncate mt-1">{t.user_input}</div>
          </button>
        ))}
        {tasks.length === 0 && <p className="text-xs text-slate-500">No tasks recorded yet.</p>}
      </div>

      <div className="lg:col-span-2 rounded-2xl bg-[#111522] border border-[#1F2942] p-5 overflow-y-auto space-y-4">
        {selected ? (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1F2942] pb-3">
              <div>
                <h3 className="text-base font-semibold text-white">{selected.title}</h3>
                <p className="text-xs text-slate-400">{selected.user_input}</p>
              </div>
              <div className="flex gap-2">
                {selected.status === 'awaiting_confirmation' && (
                  <>
                    <button
                      onClick={() => jarvisApi.confirmTask(selected.id, true).then(onRefresh)}
                      className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs text-white flex items-center gap-1"
                    >
                      <Check className="h-3.5 w-3.5" /> Approve
                    </button>
                    <button
                      onClick={() => jarvisApi.confirmTask(selected.id, false).then(onRefresh)}
                      className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-xs text-white flex items-center gap-1"
                    >
                      <X className="h-3.5 w-3.5" /> Reject
                    </button>
                  </>
                )}
                {selected.status === 'running' && (
                  <button
                    onClick={() => jarvisApi.pauseTask(selected.id).then(onRefresh)}
                    className="px-3 py-1.5 rounded-lg bg-amber-600/20 border border-amber-500/30 text-xs text-amber-300 flex items-center gap-1"
                  >
                    <Pause className="h-3.5 w-3.5" /> Pause
                  </button>
                )}
                {['running', 'pending', 'paused', 'awaiting_confirmation'].includes(selected.status) && (
                  <button
                    onClick={() => jarvisApi.cancelTask(selected.id).then(onRefresh)}
                    className="px-3 py-1.5 rounded-lg bg-rose-600/20 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-1"
                  >
                    <Square className="h-3.5 w-3.5" /> Cancel
                  </button>
                )}
              </div>
            </div>

            <div className="space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Execution Steps ({selected.steps.length})
              </div>
              {selected.steps.map((s) => (
                <div
                  key={s.id}
                  className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] space-y-1.5"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-blue-300 flex items-center gap-1.5">
                      {s.status === 'completed' ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                      ) : s.status === 'failed' ? (
                        <XCircle className="h-3.5 w-3.5 text-rose-400" />
                      ) : (
                        <Clock className="h-3.5 w-3.5 text-amber-400" />
                      )}
                      Step {s.step_index + 1}: {s.tool_name}
                    </span>
                    <span className="text-slate-400">
                      perm: {s.permission_level} • {s.verified ? 'verified' : s.status}
                    </span>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400 break-all">
                    Args: {JSON.stringify(s.arguments)}
                  </div>
                  {s.verification_note && (
                    <div className="text-[11px] text-emerald-300">{s.verification_note}</div>
                  )}
                  {s.error && <div className="text-[11px] text-rose-300">Error: {s.error}</div>}
                </div>
              ))}
            </div>

            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Execution Logs
              </div>
              <div className="rounded-xl bg-[#090B12] border border-[#1F2942] p-3 space-y-1 max-h-48 overflow-y-auto font-mono text-[11px]">
                {logs.map((l) => (
                  <div key={l.id} className="text-slate-300">
                    <span className="text-slate-500">[{new Date(l.created_at).toLocaleTimeString()}]</span>{' '}
                    <span className={l.level === 'error' ? 'text-rose-400' : 'text-blue-400'}>
                      {l.level.toUpperCase()}
                    </span>{' '}
                    {l.message}
                  </div>
                ))}
              </div>
            </div>
          </>
        ) : (
          <div className="h-full flex items-center justify-center text-xs text-slate-500">
            <Play className="h-4 w-4 mr-2" /> Select a task to inspect steps and logs.
          </div>
        )}
      </div>
    </div>
  );
};
