import React, { useEffect, useState } from 'react';
import { Brain, Cpu, Mic, Radio, Wifi, WifiOff } from 'lucide-react';
import type { SystemHealth } from '../types/jarvis';

interface TopBarProps {
  health: SystemHealth | null;
  wsConnected: boolean;
}

export const TopBar: React.FC<TopBarProps> = ({ health, wsConnected }) => {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <header className="h-16 shrink-0 px-6 border-b border-[#1F2942] bg-[#0B0E17]/90 backdrop-blur flex items-center justify-between">
      <div>
        <h1 className="text-sm font-semibold text-white">
          Welcome back, Commander
        </h1>
        <p className="text-xs text-slate-400">
          {now.toLocaleDateString(undefined, {
            weekday: 'short',
            year: 'numeric',
            month: 'short',
            day: 'numeric',
          })}{' '}
          • {now.toLocaleTimeString()}
        </p>
      </div>

      <div className="flex items-center gap-2.5 flex-wrap">
        <div
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border ${
            health?.backend_connected
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
          }`}
        >
          {health?.backend_connected ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
          <span>Backend {health?.backend_connected ? 'Online' : 'Offline'}</span>
        </div>

        <div
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border ${
            wsConnected
              ? 'bg-blue-500/10 border-blue-500/30 text-blue-300'
              : 'bg-slate-800 border-slate-700 text-slate-400'
          }`}
        >
          <Radio className="h-3.5 w-3.5" />
          <span>Live WS {wsConnected ? 'Sync' : 'Connecting'}</span>
        </div>

        <div
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border ${
            health?.ollama_running && health?.model_available
              ? 'bg-violet-500/10 border-violet-500/30 text-violet-300'
              : 'bg-amber-500/10 border-amber-500/30 text-amber-300'
          }`}
        >
          <Brain className="h-3.5 w-3.5" />
          <span>
            {health?.selected_model || 'qwen3:4b'}{' '}
            {health?.ollama_running
              ? health?.model_available
                ? '(Ready)'
                : '(Pull Model)'
              : '(Ollama Offline)'}
          </span>
        </div>

        <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border bg-[#111522] border-[#1F2942] text-slate-300">
          <Mic className="h-3.5 w-3.5 text-cyan-400" />
          <span>Mic: {health?.microphone_status || 'checking'}</span>
        </div>

        {health && (
          <div className="hidden xl:flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border bg-[#111522] border-[#1F2942] text-slate-300">
            <Cpu className="h-3.5 w-3.5 text-blue-400" />
            <span>
              CPU {health.cpu_percent}% • RAM {health.ram_used_gb}/{health.ram_total_gb} GB
            </span>
          </div>
        )}
      </div>
    </header>
  );
};
