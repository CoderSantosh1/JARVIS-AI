import React, { useEffect, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { jarvisApi } from '../services/api';

export const PermissionsPage: React.FC = () => {
  const [rules, setRules] = useState<
    Array<{ id: number; action_name: string; level: 'auto' | 'confirm' | 'blocked'; description: string }>
  >([]);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setRules(await jarvisApi.listPermissions());
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleChange = async (actionName: string, level: 'auto' | 'confirm' | 'blocked') => {
    setError(null);
    try {
      await jarvisApi.updatePermission(actionName, level);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  return (
    <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-4">
      <div>
        <h2 className="text-base font-semibold text-white flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          Permissions & Security Policy
        </h2>
        <p className="text-xs text-slate-400">
          Control which actions run automatically, require explicit confirmation, or remain strictly blocked.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="space-y-2 max-h-[calc(100vh-14rem)] overflow-y-auto">
        {rules.map((r) => (
          <div
            key={r.id}
            className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl bg-[#090B12] border border-[#1F2942]"
          >
            <div>
              <div className="text-xs font-semibold text-white font-mono">{r.action_name}</div>
              <div className="text-[11px] text-slate-400">{r.description}</div>
            </div>
            <div className="flex gap-1.5 text-xs">
              {(['auto', 'confirm', 'blocked'] as const).map((lvl) => (
                <button
                  key={lvl}
                  onClick={() => handleChange(r.action_name, lvl)}
                  className={`px-3 py-1 rounded-lg border capitalize transition ${
                    r.level === lvl
                      ? lvl === 'auto'
                        ? 'bg-emerald-500/20 border-emerald-400 text-emerald-300'
                        : lvl === 'confirm'
                        ? 'bg-amber-500/20 border-amber-400 text-amber-300'
                        : 'bg-rose-500/20 border-rose-400 text-rose-300'
                      : 'bg-[#111522] border-[#1F2942] text-slate-400 hover:text-white'
                  }`}
                >
                  {lvl}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
