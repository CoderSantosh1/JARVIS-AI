import React, { useEffect, useState } from 'react';
import { FileCode, Folder, FolderPlus, Play, Terminal, Trash2 } from 'lucide-react';
import { jarvisApi } from '../services/api';

export const ProjectsPage: React.FC = () => {
  const [projects, setProjects] = useState<Array<Record<string, any>>>([]);
  const [selected, setSelected] = useState<Record<string, any> | null>(null);
  const [entries, setEntries] = useState<Array<Record<string, any>>>([]);
  const [fileContent, setFileContent] = useState<string | null>(null);
  const [processId, setProcessId] = useState<string | null>(null);
  const [termOutput, setTermOutput] = useState<string[]>([]);

  const [name, setName] = useState('');
  const [path, setPath] = useState('D:\\home\\');
  const [stack, setStack] = useState('Next.js / React / Tailwind CSS');
  const [devCmd, setDevCmd] = useState('npm run dev');
  const [err, setErr] = useState<string | null>(null);

  const load = async () => {
    const list = await jarvisApi.listProjects();
    setProjects(list);
    if (!selected && list.length > 0) setSelected(list[0]);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  useEffect(() => {
    if (!selected) return;
    jarvisApi
      .getProjectFiles(selected.id)
      .then((r) => setEntries(r.entries || []))
      .catch(() => setEntries([]));
  }, [selected?.id]);

  useEffect(() => {
    if (!selected || !processId) return;
    const id = setInterval(async () => {
      const res = await jarvisApi.getProjectTerminal(selected.id, processId);
      if (res.ok) setTermOutput(res.output || []);
    }, 1500);
    return () => clearInterval(id);
  }, [selected?.id, processId]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    try {
      await jarvisApi.createProject({
        name: name.trim(),
        path: path.trim(),
        stack,
        dev_command: devCmd,
        approved_commands: [devCmd, 'npm run build', 'npm test'],
      });
      setName('');
      await load();
    } catch (e2) {
      setErr(e2 instanceof Error ? e2.message : String(e2));
    }
  };

  return (
    <div className="space-y-5">
      <form
        onSubmit={handleRegister}
        className="rounded-2xl bg-[#111522] border border-[#1F2942] p-5 space-y-3"
      >
        <h2 className="text-base font-semibold text-white flex items-center gap-2">
          <FolderPlus className="h-4 w-4 text-blue-400" />
          Register Local Project
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Project Name (e.g. Restaurant Website)"
            required
            className="bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
          />
          <input
            value={path}
            onChange={(e) => setPath(e.target.value)}
            placeholder="D:\home\Projects\restaurant"
            required
            className="bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
          />
          <input
            value={stack}
            onChange={(e) => setStack(e.target.value)}
            placeholder="Tech Stack"
            className="bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
          />
          <div className="flex gap-2">
            <input
              value={devCmd}
              onChange={(e) => setDevCmd(e.target.value)}
              placeholder="npm run dev"
              className="flex-1 bg-[#090B12] border border-[#1F2942] rounded-xl px-3 py-2 text-white"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold"
            >
              Add
            </button>
          </div>
        </div>
        {err && <div className="text-xs text-rose-400">{err}</div>}
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="rounded-2xl bg-[#111522] border border-[#1F2942] p-4 space-y-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Registered Projects ({projects.length})
          </h3>
          {projects.map((p) => (
            <div
              key={p.id}
              onClick={() => setSelected(p)}
              className={`p-3 rounded-xl border cursor-pointer flex items-center justify-between ${
                selected?.id === p.id
                  ? 'bg-blue-600/15 border-blue-500/40'
                  : 'bg-[#090B12] border-[#1F2942]'
              }`}
            >
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white truncate">{p.name}</div>
                <div className="text-[11px] text-slate-400 truncate">{p.path}</div>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  jarvisApi.deleteProject(p.id).then(load);
                }}
                className="p-1.5 text-slate-500 hover:text-rose-400"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>

        <div className="lg:col-span-2 rounded-2xl bg-[#111522] border border-[#1F2942] p-4 space-y-3">
          {selected ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1F2942] pb-3">
                <div>
                  <div className="text-sm font-semibold text-white">{selected.name}</div>
                  <div className="text-xs text-slate-400">{selected.stack} • {selected.path}</div>
                </div>
                <button
                  onClick={async () => {
                    const res = await jarvisApi.runProjectCommand(selected.id);
                    if (res.ok && res.process_id) setProcessId(res.process_id);
                    else if (res.error) setErr(res.error);
                  }}
                  className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white flex items-center gap-1.5"
                >
                  <Play className="h-3.5 w-3.5" /> Run ({selected.dev_command})
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="rounded-xl bg-[#090B12] border border-[#1F2942] p-3 max-h-64 overflow-y-auto space-y-1">
                  {entries.map((e) => (
                    <button
                      key={e.relative_path}
                      onClick={() => {
                        if (e.type === 'file') {
                          jarvisApi
                            .readProjectFile(selected.id, e.relative_path)
                            .then((r) => setFileContent(r.content || ''));
                        } else {
                          jarvisApi
                            .getProjectFiles(selected.id, e.relative_path)
                            .then((r) => setEntries(r.entries || []));
                        }
                      }}
                      className="w-full text-left flex items-center gap-2 px-2 py-1 rounded hover:bg-white/5 text-xs text-slate-300"
                    >
                      {e.type === 'directory' ? (
                        <Folder className="h-3.5 w-3.5 text-amber-400 shrink-0" />
                      ) : (
                        <FileCode className="h-3.5 w-3.5 text-blue-400 shrink-0" />
                      )}
                      <span className="truncate">{e.name}</span>
                    </button>
                  ))}
                </div>

                <div className="rounded-xl bg-[#090B12] border border-[#1F2942] p-3 max-h-64 overflow-y-auto font-mono text-[11px] text-slate-300 whitespace-pre-wrap">
                  {fileContent || 'Select a file to inspect its contents.'}
                </div>
              </div>

              {processId && (
                <div className="rounded-xl bg-black border border-[#1F2942] p-3">
                  <div className="text-xs text-emerald-400 flex items-center gap-1.5 mb-1">
                    <Terminal className="h-3.5 w-3.5" /> Live Process ({processId})
                  </div>
                  <div className="max-h-36 overflow-y-auto font-mono text-[11px] text-slate-300 space-y-0.5">
                    {termOutput.map((line, idx) => (
                      <div key={idx}>{line}</div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="text-xs text-slate-500 py-12 text-center">
              Register a project directory to explore files and run approved dev commands.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
