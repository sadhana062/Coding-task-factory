import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Code2, ExternalLink, RefreshCw } from "lucide-react";
import { api } from "../services/api";
import { GeneratedTask, ReferenceImplementation } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const SolutionsPage: React.FC = () => {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState<GeneratedTask[]>([]);
  const [selectedTask, setSelectedTask] = useState<GeneratedTask | null>(null);
  const [impl, setImpl] = useState<ReferenceImplementation | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const list = await api.listTasks();
      setTasks(list);
      if (list.length > 0) {
        await selectTask(list[0]);
      }
    } finally {
      setLoading(false);
    }
  };

  const selectTask = async (t: GeneratedTask) => {
    setSelectedTask(t);
    try {
      const ref = await api.getTaskImplementation(t.id);
      setImpl(ref);
    } catch {
      setImpl(null);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleRegenerate = async () => {
    if (!selectedTask) return;
    await api.regenerateTask(selectedTask.id);
    await selectTask(selectedTask);
  };

  if (loading) {
    return <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">Loading reference solutions...</div>;
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
      {/* Task List */}
      <div className="glass-card rounded-2xl p-5 space-y-3">
        <h2 className="text-base font-bold text-white">Reference Solutions ({tasks.length})</h2>
        {tasks.length === 0 ? (
          <p className="text-xs text-slate-400">No tasks generated yet.</p>
        ) : (
          <div className="space-y-2 max-h-[540px] overflow-y-auto">
            {tasks.map((t) => (
              <button
                key={t.id}
                onClick={() => selectTask(t)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  selectedTask?.id === t.id
                    ? "border-cyan-400/50 bg-blue-600/20"
                    : "border-blue-500/15 bg-white/[0.02] hover:border-blue-500/35"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-cyan-300">{t.task_code}</span>
                  <StatusBadge status={t.status} />
                </div>
                <div className="mt-1 truncate text-xs font-semibold text-white">{t.title}</div>
                <div className="mt-0.5 text-[11px] text-slate-400">
                  {t.repository_name} · {t.programming_language}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Solution Inspector */}
      <div className="glass-card rounded-2xl p-6 lg:col-span-2 space-y-4">
        {!selectedTask ? (
          <div className="py-12 text-center text-sm text-slate-400">
            Select a task to inspect its reference implementation and code diff.
          </div>
        ) : (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-blue-500/15 pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <Code2 className="h-5 w-5 text-cyan-400" />
                  <h3 className="text-base font-bold text-white">
                    {selectedTask.task_code}: {selectedTask.title}
                  </h3>
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Stored separately from original repository snapshot
                </p>
              </div>
              <div className="flex items-center gap-2">
                {impl && <StatusBadge status={impl.implementation_status} />}
                <button
                  onClick={handleRegenerate}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-purple-500/30 bg-purple-500/10 px-3 py-1.5 text-xs text-purple-200 hover:bg-purple-500/20"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Regenerate
                </button>
                <button
                  onClick={() => navigate(`/tasks/${selectedTask.id}`)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-blue-500/30 bg-blue-500/10 px-3 py-1.5 text-xs text-blue-200 hover:bg-blue-500/20"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> Open Task
                </button>
              </div>
            </div>

            {impl ? (
              <>
                <div className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-4 text-xs text-slate-300">
                  <div className="font-semibold text-white mb-1">Implementation Explanation</div>
                  {impl.explanation}
                </div>

                <div>
                  <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Changed Files ({impl.files.length})
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {impl.files.map((f, idx) => (
                      <span
                        key={idx}
                        className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 font-mono text-xs text-cyan-200"
                      >
                        {f.action.toUpperCase()}: {f.path}
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Unified Code Diff
                  </div>
                  <pre className="max-h-[380px] overflow-auto rounded-xl border border-blue-500/20 bg-[#050812] p-4 font-mono text-xs text-slate-200">
                    {impl.diff || "No diff available — manual implementation required."}
                  </pre>
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-400">No reference implementation record found.</p>
            )}
          </>
        )}
      </div>
    </div>
  );
};
