import React, { useEffect, useState } from 'react';
import { AppWindow, Camera, Monitor, Play, Square } from 'lucide-react';
import { API_URL, jarvisApi } from '../services/api';

export const DesktopPage: React.FC = () => {
  const [desktopState, setDesktopState] = useState<{ screen: Record<string, any>; running_applications: Array<{ pid: number; name: string }> } | null>(null);
  const [approvedApps, setApprovedApps] = useState<Array<Record<string, any>>>([]);
  const [screenshots, setScreenshots] = useState<Array<{ filename: string; url: string; size_bytes: number }>>([]);
  const [activeShot, setActiveShot] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const load = async () => {
    const [st, apps, shots] = await Promise.all([
      jarvisApi.getDesktopState(),
      jarvisApi.listApprovedApps(),
      jarvisApi.listScreenshots(),
    ]);
    setDesktopState(st);
    setApprovedApps(apps);
    setScreenshots(shots);
    if (!activeShot && shots.length > 0) {
      setActiveShot(`${API_URL}${shots[0].url}`);
    }
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  return (
    <div className="space-y-5">
      <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Monitor className="h-4 w-4 text-blue-400" />
              Windows Desktop Control
            </h2>
            <p className="text-xs text-slate-400">
              Screen: {desktopState?.screen?.width}x{desktopState?.screen?.height} • Active Window:{' '}
              {desktopState?.screen?.active_window || '—'} • PyAutoGUI Fail-Safe: Enabled
            </p>
          </div>
          <button
            onClick={async () => {
              const res = await jarvisApi.captureDesktopScreenshot();
              if (res.url) setActiveShot(`${API_URL}${res.url}?t=${Date.now()}`);
              setMsg(`Captured desktop screenshot (${res.width}x${res.height})`);
              load();
            }}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white flex items-center gap-1.5"
          >
            <Camera className="h-4 w-4" /> Capture Desktop Screenshot
          </button>
        </div>

        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
          Approved Applications
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2.5">
          {approvedApps.map((app) => (
            <div
              key={app.id}
              className="p-3 rounded-xl bg-[#090B12] border border-[#1F2942] flex items-center justify-between gap-2"
            >
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white capitalize truncate">{app.name}</div>
                <div className="text-[10px] text-slate-500 truncate">{app.category}</div>
              </div>
              <div className="flex gap-1 shrink-0">
                <button
                  title="Launch"
                  onClick={async () => {
                    const res = await jarvisApi.openApp(app.name);
                    setMsg(res.message || res.error || 'Launched');
                    load();
                  }}
                  className="p-1.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/30 text-emerald-300"
                >
                  <Play className="h-3 w-3" />
                </button>
                <button
                  title="Close"
                  onClick={async () => {
                    const res = await jarvisApi.closeApp(app.name);
                    setMsg(res.message || res.error || 'Closed');
                    load();
                  }}
                  className="p-1.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/30 text-rose-300"
                >
                  <Square className="h-3 w-3" />
                </button>
              </div>
            </div>
          ))}
        </div>

        {msg && <div className="mt-3 text-xs text-blue-300">{msg}</div>}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 rounded-2xl bg-[#111522] border border-[#1F2942] p-4">
          <div className="text-xs font-semibold text-slate-300 mb-2">Latest Desktop Capture</div>
          {activeShot ? (
            <img src={activeShot} alt="Desktop" className="w-full max-h-[380px] object-contain rounded-xl bg-black" />
          ) : (
            <div className="h-48 flex items-center justify-center text-xs text-slate-500">
              Click &ldquo;Capture Desktop Screenshot&rdquo; to inspect the live screen.
            </div>
          )}
        </div>

        <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4">
          <div className="text-xs font-semibold text-slate-300 mb-2 flex items-center gap-1.5">
            <AppWindow className="h-3.5 w-3.5 text-emerald-400" />
            Recent Screenshots ({screenshots.length})
          </div>
          <div className="space-y-1.5 max-h-80 overflow-y-auto">
            {screenshots.map((s) => (
              <button
                key={s.filename}
                onClick={() => setActiveShot(`${API_URL}${s.url}`)}
                className="w-full text-left px-3 py-2 rounded-lg bg-[#090B12] border border-[#1F2942] hover:border-blue-500/40 text-xs text-slate-300 truncate"
              >
                {s.filename}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
