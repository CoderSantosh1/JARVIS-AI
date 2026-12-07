import React, { useEffect, useState } from 'react';
import { Brain, CheckCircle2, RefreshCw, Save, Terminal } from 'lucide-react';
import { jarvisApi } from '../services/api';

interface SettingsPageProps {
  onRefresh: () => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({ onRefresh }) => {
  const [settings, setSettings] = useState<Record<string, string>>({});
  const [ollamaStatus, setOllamaStatus] = useState<Record<string, any> | null>(null);
  const [testResult, setTestResult] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const load = async () => {
    const [s, o] = await Promise.all([jarvisApi.getSettings(), jarvisApi.getOllamaStatus()]);
    setSettings(s);
    setOllamaStatus(o);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleSave = async () => {
    await jarvisApi.updateSettings(settings);
    setSavedMsg('Settings saved to SQLite.');
    await load();
    onRefresh();
  };

  return (
    <div className="space-y-5 max-w-4xl">
      <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Brain className="h-4 w-4 text-violet-400" />
              Local AI Engine (Ollama)
            </h2>
            <p className="text-xs text-slate-400">
              100% local LLM inference — no OpenAI API key required.
            </p>
          </div>
          <button
            onClick={async () => {
              setTestResult('Testing Ollama connection...');
              const res = await jarvisApi.testOllama(
                settings.ollama_base_url,
                settings.ollama_model
              );
              setTestResult(res.message);
              load();
            }}
            className="px-3.5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-xs font-semibold text-white flex items-center gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Test Connection
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <div>
            <label className="text-slate-400 block mb-1">Ollama Base URL</label>
            <input
              value={settings.ollama_base_url || 'http://127.0.0.1:11434'}
              onChange={(e) => setSettings({ ...settings, ollama_base_url: e.target.value })}
              className="w-full bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
            />
          </div>
          <div>
            <label className="text-slate-400 block mb-1">Selected Model</label>
            <input
              value={settings.ollama_model || 'qwen3:4b'}
              onChange={(e) => setSettings({ ...settings, ollama_model: e.target.value })}
              className="w-full bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
            />
          </div>
        </div>

        {ollamaStatus && (
          <div className="rounded-xl bg-[#090B12] border border-[#1F2942] p-3.5 text-xs space-y-1.5">
            <div className="flex flex-wrap gap-4">
              <span>
                Installed:{' '}
                <strong className={ollamaStatus.installed ? 'text-emerald-400' : 'text-amber-300'}>
                  {ollamaStatus.installed ? 'Yes' : 'No'}
                </strong>
              </span>
              <span>
                Running:{' '}
                <strong className={ollamaStatus.running ? 'text-emerald-400' : 'text-rose-400'}>
                  {ollamaStatus.running ? 'Online' : 'Offline'}
                </strong>
              </span>
              <span>
                Model Ready:{' '}
                <strong className={ollamaStatus.model_available ? 'text-emerald-400' : 'text-amber-300'}>
                  {ollamaStatus.model_available ? 'Yes' : 'Not Pulled'}
                </strong>
              </span>
            </div>
            {!ollamaStatus.running && ollamaStatus.instructions && (
              <div className="pt-2 text-slate-300 space-y-1 font-mono text-[11px]">
                <div className="text-amber-300 flex items-center gap-1">
                  <Terminal className="h-3.5 w-3.5" /> Setup Instructions:
                </div>
                <div>1. Install: {ollamaStatus.instructions.winget_command} (or {ollamaStatus.instructions.windows_download_url})</div>
                <div>2. Pull model: {ollamaStatus.instructions.pull_default_model}</div>
                <div>3. Start server: {ollamaStatus.instructions.start_server}</div>
              </div>
            )}
          </div>
        )}

        {testResult && (
          <div className="text-xs text-blue-300 bg-blue-500/10 border border-blue-500/30 rounded-xl p-3">
            {testResult}
          </div>
        )}
      </div>

      <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-3">
        <h2 className="text-base font-semibold text-white">Automation & General</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <label className="flex items-center justify-between p-3 rounded-xl bg-[#090B12] border border-[#1F2942]">
            <span>Confirm Sensitive Actions</span>
            <input
              type="checkbox"
              checked={settings.confirm_sensitive_actions !== 'false'}
              onChange={(e) =>
                setSettings({ ...settings, confirm_sensitive_actions: String(e.target.checked) })
              }
            />
          </label>
          <label className="flex items-center justify-between p-3 rounded-xl bg-[#090B12] border border-[#1F2942]">
            <span>Headless Browser (Hide Chromium)</span>
            <input
              type="checkbox"
              checked={settings.browser_headless === 'true'}
              onChange={(e) =>
                setSettings({ ...settings, browser_headless: String(e.target.checked) })
              }
            />
          </label>
        </div>

        <div className="flex items-center justify-between pt-2">
          <button
            onClick={handleSave}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white flex items-center gap-1.5"
          >
            <Save className="h-3.5 w-3.5" /> Save Settings
          </button>
          {savedMsg && (
            <span className="text-xs text-emerald-400 flex items-center gap-1">
              <CheckCircle2 className="h-3.5 w-3.5" /> {savedMsg}
            </span>
          )}
        </div>
      </div>
    </div>
  );
};
