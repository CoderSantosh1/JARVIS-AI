import React from 'react';
import { Activity, AppWindow, Cpu, Globe, HardDrive, Terminal } from 'lucide-react';
import type { SystemHealth, TaskItem, WsEvent } from '../types/jarvis';

interface RightStatusPanelProps {
  health: SystemHealth | null;
  activeTask?: TaskItem | null;
  events: WsEvent[];
}

export const RightStatusPanel: React.FC<RightStatusPanelProps> = ({
  health,
  activeTask,
  events,
}) => {
  return (
    <aside className="hidden lg:flex w-80 shrink-0 border-l border-[#1F2942] bg-[#0D101B] flex-col p-4 gap-4 overflow-y-auto">
      {/* Current Execution */}
      <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-3.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-blue-400 uppercase tracking-wider mb-2">
          <Terminal className="h-3.5 w-3.5" />
          Current Execution
        </div>
        {activeTask ? (
          <div className="space-y-2">
            <div className="text-sm font-medium text-white truncate">{activeTask.title}</div>
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Status: {activeTask.status}</span>
              <span>{activeTask.progress}%</span>
            </div>
            <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-blue-500 to-violet-500 transition-all"
                style={{ width: `${activeTask.progress}%` }}
              />
            </div>
            <div className="space-y-1 pt-1">
              {activeTask.steps.map((s) => (
                <div
                  key={s.id}
                  className="text-[11px] flex items-center justify-between text-slate-300 bg-[#090B12] px-2 py-1 rounded border border-[#1F2942]"
                >
                  <span className="truncate">{s.tool_name}</span>
                  <span
                    className={
                      s.status === 'completed'
                        ? 'text-emerald-400'
                        : s.status === 'failed'
                        ? 'text-rose-400'
                        : 'text-amber-300'
                    }
                  >
                    {s.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-xs text-slate-500">No active task executing.</p>
        )}
      </div>

      {/* Browser Session */}
      <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-3.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-cyan-400 uppercase tracking-wider mb-2">
          <Globe className="h-3.5 w-3.5" />
          Browser Session
        </div>
        <div className="text-xs text-slate-300">
          State:{' '}
          <span className={health?.browser_active ? 'text-emerald-400' : 'text-slate-400'}>
            {health?.browser_active ? 'Chromium Active' : 'Idle'}
          </span>
        </div>
        {health?.browser_url && (
          <div className="mt-1 text-[11px] text-blue-300 truncate">{health.browser_url}</div>
        )}
      </div>

      {/* Computer Status */}
      <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-3.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-violet-400 uppercase tracking-wider mb-2">
          <Cpu className="h-3.5 w-3.5" />
          Computer Telemetry
        </div>
        {health ? (
          <div className="space-y-1.5 text-xs text-slate-300">
            <div className="flex justify-between">
              <span className="text-slate-400">CPU Load</span>
              <span>{health.cpu_percent}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Memory</span>
              <span>
                {health.ram_used_gb} / {health.ram_total_gb} GB ({health.ram_percent}%)
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400 shrink-0">GPU</span>
              <span className="truncate text-right">{health.gpu_name || 'Integrated / CPU'}</span>
            </div>
          </div>
        ) : (
          <p className="text-xs text-slate-500">Waiting for telemetry...</p>
        )}
      </div>

      {/* Running Apps */}
      <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-3.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-2">
          <AppWindow className="h-3.5 w-3.5" />
          Running Processes
        </div>
        <div className="max-h-36 overflow-y-auto space-y-1">
          {(health?.running_applications || []).slice(0, 12).map((app) => (
            <div
              key={`${app.pid}-${app.name}`}
              className="flex items-center justify-between text-[11px] text-slate-300 py-0.5"
            >
              <span className="truncate">{app.name}</span>
              <span className="text-slate-500 font-mono">#{app.pid}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Live Events */}
      <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-3.5 flex-1 min-h-[150px]">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
          <Activity className="h-3.5 w-3.5 text-blue-400" />
          Recent Activity
        </div>
        <div className="space-y-1.5 max-h-44 overflow-y-auto">
          {events.slice(0, 10).map((ev, i) => (
            <div key={i} className="text-[11px] bg-[#090B12] border border-[#1F2942] rounded p-2">
              <div className="text-blue-300 font-medium">{ev.event}</div>
              <div className="text-slate-500 truncate">
                {new Date(ev.timestamp).toLocaleTimeString()}
              </div>
            </div>
          ))}
          {events.length === 0 && (
            <div className="text-xs text-slate-500 flex items-center gap-1.5">
              <HardDrive className="h-3.5 w-3.5" /> Listening for live backend events...
            </div>
          )}
        </div>
      </div>
    </aside>
  );
};
