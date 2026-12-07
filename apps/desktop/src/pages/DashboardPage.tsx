import React, { useState } from 'react';
import { ArrowRight, Camera, Chrome, Code2, Play, Square, Terminal } from 'lucide-react';
import { VoiceOrb } from '../components/VoiceOrb';
import { API_URL, jarvisApi } from '../services/api';
import type { JarvisAgentState, TaskItem } from '../types/jarvis';

interface DashboardPageProps {
  agentState: JarvisAgentState;
  setAgentState: (s: JarvisAgentState) => void;
  tasks: TaskItem[];
  onRefresh: () => void;
}

const QUICK_COMMANDS = [
  'Chrome kholo aur Google open karo',
  'VS Code open karo',
  'Screenshot dikhao',
  'YouTube kholo',
];

export const DashboardPage: React.FC<DashboardPageProps> = ({
  agentState,
  setAgentState,
  tasks,
  onRefresh,
}) => {
  const [command, setCommand] = useState('');
  const [listeningPtt, setListeningPtt] = useState(false);
  const [replyBox, setReplyBox] = useState<string | null>(null);
  const [screenshotUrl, setScreenshotUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const runCommand = async (cmdText: string) => {
    const trimmed = cmdText.trim();
    if (!trimmed) return;
    setBusy(true);
    setAgentState('thinking');
    setReplyBox(null);
    try {
      const res = await jarvisApi.sendChat(trimmed);
      setReplyBox(res.reply + (res.fallback_note ? `\nNote: ${res.fallback_note}` : ''));
      if (res.task?.steps) {
        const shotStep = res.task.steps.find(
          (s) => s.tool_name === 'desktop_screenshot' || s.tool_name === 'browser_screenshot'
        );
        const url = shotStep?.result?.url as string | undefined;
        if (url) setScreenshotUrl(`${API_URL}${url}?t=${Date.now()}`);
      }
      setCommand('');
      onRefresh();
    } catch (err) {
      setReplyBox(`Error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setBusy(false);
      setAgentState('idle');
    }
  };

  const handleTogglePtt = async () => {
    if (!listeningPtt) {
      const res = await jarvisApi.startPtt();
      if (res.ok) {
        setListeningPtt(true);
        setAgentState('listening');
      } else {
        setReplyBox(res.error || 'Could not start microphone.');
      }
    } else {
      setListeningPtt(false);
      setAgentState('thinking');
      const res = await jarvisApi.stopPtt();
      if (res.ok && res.text) {
        setCommand(res.text);
        await runCommand(res.text);
      } else {
        setReplyBox(res.error || 'No speech recognized.');
        setAgentState('idle');
      }
    }
  };

  const activeTask = tasks.find((t) =>
    ['running', 'awaiting_confirmation', 'paused'].includes(t.status)
  );

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-gradient-to-b from-[#111522] to-[#0B0E17] border border-[#1F2942] p-6">
        <VoiceOrb
          state={agentState}
          listeningPtt={listeningPtt}
          wakeWordActive={false}
          muted={false}
          onTogglePtt={handleTogglePtt}
        />

        <form
          onSubmit={(e) => {
            e.preventDefault();
            runCommand(command);
          }}
          className="mt-4 max-w-2xl mx-auto flex gap-2"
        >
          <input
            value={command}
            onChange={(e) => setCommand(e.target.value)}
            placeholder="Speak or type in Hindi, English, or Hinglish (e.g. 'Chrome kholo aur Google open karo')..."
            className="flex-1 bg-[#090B12] border border-[#1F2942] focus:border-blue-500 rounded-xl px-4 py-3 text-sm text-white placeholder-slate-500 outline-none"
          />
          <button
            type="submit"
            disabled={busy || !command.trim()}
            className="px-5 py-3 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-500 hover:to-violet-500 disabled:opacity-40 text-white text-sm font-semibold flex items-center gap-2 transition"
          >
            <span>{busy ? 'Running...' : 'Execute'}</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        {replyBox && (
          <div className="mt-4 max-w-2xl mx-auto rounded-xl bg-[#090B12] border border-blue-500/30 p-3.5 text-sm text-slate-200 whitespace-pre-wrap">
            {replyBox}
          </div>
        )}

        {screenshotUrl && (
          <div className="mt-4 max-w-2xl mx-auto rounded-xl overflow-hidden border border-[#1F2942] bg-black">
            <img src={screenshotUrl} alt="Captured screenshot" className="w-full max-h-64 object-contain" />
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {QUICK_COMMANDS.map((cmd, idx) => (
          <button
            key={cmd}
            onClick={() => runCommand(cmd)}
            className="flex items-center gap-2.5 p-3.5 rounded-xl bg-[#111522] hover:bg-[#161B2E] border border-[#1F2942] hover:border-blue-500/40 text-left text-xs text-slate-200 transition"
          >
            {idx === 0 ? (
              <Chrome className="h-4 w-4 text-blue-400 shrink-0" />
            ) : idx === 1 ? (
              <Code2 className="h-4 w-4 text-violet-400 shrink-0" />
            ) : idx === 2 ? (
              <Camera className="h-4 w-4 text-cyan-400 shrink-0" />
            ) : (
              <Play className="h-4 w-4 text-emerald-400 shrink-0" />
            )}
            <span className="truncate">{cmd}</span>
          </button>
        ))}
      </div>

      {/* Active Task & Recent Commands */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Terminal className="h-4 w-4 text-blue-400" />
              Active Task Monitor
            </h2>
            {activeTask && (
              <button
                onClick={() => jarvisApi.cancelTask(activeTask.id).then(onRefresh)}
                className="px-2.5 py-1 rounded-lg bg-rose-600/20 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-1"
              >
                <Square className="h-3 w-3" /> Stop
              </button>
            )}
          </div>
          {activeTask ? (
            <div className="space-y-2">
              <div className="text-sm text-slate-200">{activeTask.user_input}</div>
              <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-blue-500 to-violet-500"
                  style={{ width: `${activeTask.progress}%` }}
                />
              </div>
              <div className="text-xs text-slate-400">
                Status: {activeTask.status} • Step {activeTask.current_step + 1}/{activeTask.total_steps}
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-500">All tasks idle. Issue a voice or text command above.</p>
          )}
        </div>

        <div className="rounded-xl bg-[#111522] border border-[#1F2942] p-4">
          <h2 className="text-sm font-semibold text-white mb-3">Recent Commands</h2>
          <div className="space-y-2 max-h-40 overflow-y-auto">
            {tasks.slice(0, 5).map((t) => (
              <div
                key={t.id}
                className="flex items-center justify-between px-3 py-2 rounded-lg bg-[#090B12] border border-[#1F2942] text-xs"
              >
                <span className="truncate text-slate-200">{t.user_input}</span>
                <span
                  className={`ml-2 shrink-0 px-2 py-0.5 rounded-full text-[10px] ${
                    t.status === 'completed'
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : t.status === 'failed'
                      ? 'bg-rose-500/15 text-rose-300'
                      : 'bg-blue-500/15 text-blue-300'
                  }`}
                >
                  {t.status}
                </span>
              </div>
            ))}
            {tasks.length === 0 && (
              <p className="text-xs text-slate-500">No commands executed yet.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
