import React from 'react';
import {
  Activity,
  Cpu,
  FolderGit2,
  Globe,
  History,
  LayoutDashboard,
  MessageSquare,
  Mic,
  Monitor,
  Settings,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import type { ScreenId } from '../types/jarvis';

interface SidebarProps {
  activeScreen: ScreenId;
  onSelect: (screen: ScreenId) => void;
  onEmergencyStop: () => void;
  pendingConfirmations: number;
}

const NAV_ITEMS: Array<{ id: ScreenId; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'chat', label: 'AI Assistant', icon: MessageSquare },
  { id: 'voice', label: 'Voice Control', icon: Mic },
  { id: 'browser', label: 'Browser Auto', icon: Globe },
  { id: 'desktop', label: 'Computer Control', icon: Monitor },
  { id: 'projects', label: 'Projects', icon: FolderGit2 },
  { id: 'tasks', label: 'Tasks', icon: Activity },
  { id: 'history', label: 'History', icon: History },
  { id: 'permissions', label: 'Permissions', icon: ShieldCheck },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activeScreen,
  onSelect,
  onEmergencyStop,
  pendingConfirmations,
}) => {
  return (
    <aside className="w-60 shrink-0 bg-[#111522]/90 border-r border-[#1F2942] flex flex-col justify-between p-4">
      <div>
        <div className="flex items-center gap-3 px-2 py-3 mb-4 rounded-xl bg-gradient-to-r from-blue-600/15 to-violet-600/10 border border-blue-500/20">
          <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-500/30">
            <Cpu className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wider text-white">JARVIS AI</div>
            <div className="text-[11px] text-blue-400/90">Local Neural Agent</div>
          </div>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeScreen === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onSelect(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm transition-all ${
                  active
                    ? 'bg-gradient-to-r from-blue-600/25 to-violet-600/15 text-white border border-blue-500/40 shadow-sm shadow-blue-500/10'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-white/5 border border-transparent'
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className={`h-4 w-4 ${active ? 'text-blue-400' : 'text-slate-500'}`} />
                  <span>{item.label}</span>
                </span>
                {item.id === 'tasks' && pendingConfirmations > 0 && (
                  <span className="px-1.5 py-0.5 text-[10px] font-semibold rounded-full bg-amber-500/20 text-amber-300 border border-amber-400/40">
                    {pendingConfirmations}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="pt-3 border-t border-[#1F2942] space-y-2">
        <button
          onClick={onEmergencyStop}
          className="w-full flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl bg-rose-600/20 hover:bg-rose-600/30 border border-rose-500/40 text-rose-300 text-xs font-semibold tracking-wide transition"
        >
          <ShieldAlert className="h-4 w-4" />
          EMERGENCY STOP (Ctrl+Shift+X)
        </button>
      </div>
    </aside>
  );
};
