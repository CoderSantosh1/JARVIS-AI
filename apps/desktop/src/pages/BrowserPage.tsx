import React, { useEffect, useState } from 'react';
import { Camera, Globe, MousePointer, Play, Power, ArrowDown, ArrowUp } from 'lucide-react';
import { API_URL, jarvisApi } from '../services/api';

export const BrowserPage: React.FC = () => {
  const [state, setState] = useState<{ active: boolean; url?: string; title?: string; last_screenshot?: string }>({ active: false });
  const [urlInput, setUrlInput] = useState('https://www.google.com');
  const [selector, setSelector] = useState('textarea[name="q"]');
  const [typeText, setTypeText] = useState('');
  const [shotUrl, setShotUrl] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const load = async () => {
    const s = await jarvisApi.getBrowserState();
    setState(s);
    if (s.last_screenshot) setShotUrl(`${API_URL}${s.last_screenshot}`);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Globe className="h-4 w-4 text-cyan-400" />
              Isolated Playwright Browser Automation
            </h2>
            <p className="text-xs text-slate-400">
              Runs in an isolated Chromium profile — never reads your personal Chrome cookies or passwords.
            </p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={async () => {
                await jarvisApi.startBrowser(false);
                setStatusMsg('Visible Chromium launched.');
                load();
              }}
              className="px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white flex items-center gap-1.5"
            >
              <Play className="h-3.5 w-3.5" /> Start Chromium
            </button>
            <button
              onClick={async () => {
                await jarvisApi.closeBrowser();
                setStatusMsg('Browser closed.');
                load();
              }}
              className="px-3.5 py-2 rounded-xl bg-rose-600/20 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-1.5"
            >
              <Power className="h-3.5 w-3.5" /> Close
            </button>
          </div>
        </div>

        <div className="flex gap-2 mb-3">
          <input
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            placeholder="https://example.com"
            className="flex-1 bg-[#090B12] border border-[#1F2942] rounded-xl px-3.5 py-2 text-sm text-white"
          />
          <button
            onClick={async () => {
              const res = (await jarvisApi.navigateBrowser(urlInput)) as Record<string, any>;
              setStatusMsg(`Navigated: ${res.title || res.current_url}`);
              load();
            }}
            className="px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-xs font-medium text-white"
          >
            Navigate
          </button>
          <button
            onClick={async () => {
              const res = await jarvisApi.screenshotBrowser();
              if (res.url) setShotUrl(`${API_URL}${res.url}?t=${Date.now()}`);
              setStatusMsg(`Captured ${res.filename}`);
            }}
            className="px-4 py-2 rounded-xl bg-[#090B12] border border-[#1F2942] hover:border-cyan-400/50 text-xs text-cyan-300 flex items-center gap-1.5"
          >
            <Camera className="h-3.5 w-3.5" /> Screenshot
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-2 mb-3">
          <input
            value={selector}
            onChange={(e) => setSelector(e.target.value)}
            placeholder="CSS / text selector"
            className="bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-xs text-white"
          />
          <input
            value={typeText}
            onChange={(e) => setTypeText(e.target.value)}
            placeholder="Text to type into selector..."
            className="bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-xs text-white"
          />
          <div className="flex gap-2">
            <button
              onClick={() => jarvisApi.clickBrowser(selector).then(() => setStatusMsg(`Clicked ${selector}`))}
              className="flex-1 px-3 py-2 rounded-xl bg-[#090B12] border border-[#1F2942] text-xs text-slate-200 flex items-center justify-center gap-1"
            >
              <MousePointer className="h-3.5 w-3.5" /> Click
            </button>
            <button
              onClick={() => jarvisApi.typeBrowser(selector, typeText).then(() => setStatusMsg(`Typed into ${selector}`))}
              className="flex-1 px-3 py-2 rounded-xl bg-[#090B12] border border-[#1F2942] text-xs text-slate-200"
            >
              Type
            </button>
            <button
              onClick={() => jarvisApi.scrollBrowser('up', 400)}
              className="p-2 rounded-xl bg-[#090B12] border border-[#1F2942] text-slate-300"
            >
              <ArrowUp className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={() => jarvisApi.scrollBrowser('down', 400)}
              className="p-2 rounded-xl bg-[#090B12] border border-[#1F2942] text-slate-300"
            >
              <ArrowDown className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <div className="text-xs text-slate-400 flex flex-wrap gap-4">
          <span>Status: {state.active ? 'Active' : 'Stopped'}</span>
          <span>Title: {state.title || '—'}</span>
          <span>URL: {state.url || '—'}</span>
        </div>
        {statusMsg && <div className="mt-2 text-xs text-blue-300">{statusMsg}</div>}
      </div>

      {shotUrl && (
        <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4">
          <div className="text-xs font-semibold text-slate-300 mb-2">Live Page Screenshot</div>
          <img src={shotUrl} alt="Browser page" className="w-full max-h-[420px] object-contain rounded-xl bg-black" />
        </div>
      )}
    </div>
  );
};
