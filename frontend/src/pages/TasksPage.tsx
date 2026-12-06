import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Download,
  Eye,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api } from "../services/api";
import { GeneratedTask, Repository } from "../types";
import { StatusBadge } from "../components/StatusBadge";

const PAGE_SIZE = 8;

export const TasksPage: React.FC = () => {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState<GeneratedTask[]>([]);
  const [repos, setRepos] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [repoFilter, setRepoFilter] = useState("");
  const [difficultyFilter, setDifficultyFilter] = useState("");
  const [languageFilter, setLanguageFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const loadData = async () => {
    setLoading(true);
    try {
      const [taskList, repoList] = await Promise.all([
        api.listTasks({
          repository_id: repoFilter,
          difficulty: difficultyFilter,
          language: languageFilter,
          category: categoryFilter,
          status: statusFilter,
          search,
        }),
        api.listRepositories(),
      ]);
      setTasks(taskList);
      setRepos(repoList);
      setPage(1);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [repoFilter, difficultyFilter, languageFilter, categoryFilter, statusFilter]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadData();
  };

  const handleDelete = async (id: number, code: string) => {
    if (!confirm(`Delete task ${code}?`)) return;
    await api.deleteTask(id);
    await loadData();
  };

  const handleRegenerate = async (id: number) => {
    await api.regenerateTask(id);
    await loadData();
  };

  const uniqueLanguages = Array.from(new Set(tasks.map((t) => t.programming_language).filter(Boolean)));
  const uniqueCategories = Array.from(new Set(tasks.map((t) => t.category).filter(Boolean)));

  const totalPages = Math.max(1, Math.ceil(tasks.length / PAGE_SIZE));
  const pagedTasks = tasks.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <div className="space-y-6">
      {/* Filter Bar */}
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white">Generated Coding Tasks ({tasks.length})</h2>
            <p className="text-xs text-slate-400">
              Search, filter, inspect, regenerate, and export downloadable task packages
            </p>
          </div>
          <button
            onClick={() => navigate("/generator")}
            className="glow-button inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
          >
            <Sparkles className="h-3.5 w-3.5" /> New Task
          </button>
        </div>

        <form onSubmit={handleSearchSubmit} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search title or CTF code..."
              className="w-full rounded-xl border border-blue-500/20 bg-[#070B18] py-2 pl-9 pr-3 text-xs text-white placeholder-slate-500 outline-none focus:border-cyan-400"
            />
          </div>

          <select
            value={repoFilter}
            onChange={(e) => setRepoFilter(e.target.value)}
            className="rounded-xl border border-blue-500/20 bg-[#070B18] px-3 py-2 text-xs text-slate-200 outline-none"
          >
            <option value="">All Repositories</option>
            {repos.map((r) => (
              <option key={r.id} value={String(r.id)}>
                {r.name}
              </option>
            ))}
          </select>

          <select
            value={difficultyFilter}
            onChange={(e) => setDifficultyFilter(e.target.value)}
            className="rounded-xl border border-blue-500/20 bg-[#070B18] px-3 py-2 text-xs text-slate-200 outline-none"
          >
            <option value="">All Difficulties</option>
            <option value="Beginner">Beginner</option>
            <option value="Intermediate">Intermediate</option>
            <option value="Advanced">Advanced</option>
          </select>

          <select
            value={languageFilter}
            onChange={(e) => setLanguageFilter(e.target.value)}
            className="rounded-xl border border-blue-500/20 bg-[#070B18] px-3 py-2 text-xs text-slate-200 outline-none"
          >
            <option value="">All Languages</option>
            {uniqueLanguages.map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-blue-500/20 bg-[#070B18] px-3 py-2 text-xs text-slate-200 outline-none"
          >
            <option value="">All Statuses</option>
            <option value="generated">Generated</option>
            <option value="validated">Validated</option>
            <option value="failed">Failed</option>
            <option value="blocked">Blocked</option>
            <option value="draft">Draft</option>
          </select>
        </form>

        {uniqueCategories.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            <button
              onClick={() => setCategoryFilter("")}
              className={`rounded-lg px-2.5 py-1 text-[11px] font-medium ${
                categoryFilter === ""
                  ? "bg-blue-600/30 text-white border border-blue-500/40"
                  : "bg-white/[0.03] text-slate-400"
              }`}
            >
              All Categories
            </button>
            {uniqueCategories.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategoryFilter(cat)}
                className={`rounded-lg px-2.5 py-1 text-[11px] font-medium ${
                  categoryFilter === cat
                    ? "bg-blue-600/30 text-white border border-blue-500/40"
                    : "bg-white/[0.03] text-slate-400 hover:text-slate-200"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Tasks Table */}
      <div className="glass-card overflow-hidden rounded-2xl">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-400">Loading tasks...</div>
        ) : pagedTasks.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-400">
            No generated coding tasks match your filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-blue-500/15 bg-white/[0.02] text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-5 py-3.5">Task</th>
                  <th className="px-4 py-3.5">Repository</th>
                  <th className="px-4 py-3.5">Category</th>
                  <th className="px-4 py-3.5">Difficulty</th>
                  <th className="px-4 py-3.5">Language</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-blue-500/10">
                {pagedTasks.map((t) => (
                  <tr key={t.id} className="hover:bg-white/[0.02] transition">
                    <td className="px-5 py-4">
                      <button
                        onClick={() => navigate(`/tasks/${t.id}`)}
                        className="text-left font-semibold text-white hover:text-cyan-300"
                      >
                        <span className="mr-2 font-mono text-cyan-400">{t.task_code}</span>
                        {t.title}
                      </button>
                      <div className="mt-0.5 text-[11px] text-slate-400">
                        Module: <code>{t.target_module || "N/A"}</code>
                      </div>
                    </td>
                    <td className="px-4 py-4 text-slate-300">{t.repository_name}</td>
                    <td className="px-4 py-4 text-slate-300">{t.category}</td>
                    <td className="px-4 py-4 text-slate-200">{t.difficulty}</td>
                    <td className="px-4 py-4 text-cyan-300">{t.programming_language}</td>
                    <td className="px-4 py-4">
                      <StatusBadge status={t.status} />
                    </td>
                    <td className="px-5 py-4 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          onClick={() => navigate(`/tasks/${t.id}`)}
                          className="rounded-lg border border-blue-500/25 bg-blue-500/10 p-1.5 text-blue-200 hover:bg-blue-500/20"
                          title="View Details"
                        >
                          <Eye className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => handleRegenerate(t.id)}
                          className="rounded-lg border border-purple-500/25 bg-purple-500/10 p-1.5 text-purple-200 hover:bg-purple-500/20"
                          title="Regenerate Artifacts"
                        >
                          <RefreshCw className="h-3.5 w-3.5" />
                        </button>
                        <a
                          href={`/api/tasks/${t.id}/export`}
                          className="rounded-lg border border-cyan-500/25 bg-cyan-500/10 p-1.5 text-cyan-200 hover:bg-cyan-500/20"
                          title="Download Task ZIP Package"
                        >
                          <Download className="h-3.5 w-3.5" />
                        </a>
                        <button
                          onClick={() => handleDelete(t.id, t.task_code)}
                          className="rounded-lg border border-rose-500/25 bg-rose-500/10 p-1.5 text-rose-300 hover:bg-rose-500/20"
                          title="Delete Task"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-blue-500/15 px-5 py-3 text-xs text-slate-400">
            <span>
              Page {page} of {totalPages}
            </span>
            <div className="flex gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="rounded-lg border border-blue-500/20 px-3 py-1 disabled:opacity-40"
              >
                Previous
              </button>
              <button
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="rounded-lg border border-blue-500/20 px-3 py-1 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
