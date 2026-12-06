import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Archive,
  Box,
  GitBranch,
  GitCommit,
  Globe,
  Loader2,
  Microscope,
  Package,
  RefreshCw,
  Trash2,
  Upload,
} from "lucide-react";
import { api } from "../services/api";
import { Repository } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const RepositoriesPage: React.FC = () => {
  const navigate = useNavigate();
  const [repos, setRepos] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

  // Upload state
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [zipName, setZipName] = useState("");
  const [uploading, setUploading] = useState(false);

  // Clone state
  const [gitUrl, setGitUrl] = useState("");
  const [gitName, setGitName] = useState("");
  const [gitBranch, setGitBranch] = useState("");
  const [cloning, setCloning] = useState(false);

  const [analyzingId, setAnalyzingId] = useState<number | null>(null);

  const loadRepos = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listRepositories();
      setRepos(data);
    } catch (err: any) {
      setError(err.message || "Failed to load repositories.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRepos();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!zipFile) return;
    setUploading(true);
    setError(null);
    setBanner(null);
    try {
      const created = await api.uploadRepository(zipFile, zipName, true);
      setZipFile(null);
      setZipName("");
      setBanner(`Uploaded and analyzed "${created.name}".`);
      await loadRepos();
    } catch (err: any) {
      setError(err.message || "Repository upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleClone = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!gitUrl.trim()) return;
    setCloning(true);
    setError(null);
    setBanner(null);
    try {
      const created = await api.cloneRepository({
        url: gitUrl.trim(),
        name: gitName.trim() || undefined,
        branch: gitBranch.trim() || undefined,
      });
      setGitUrl("");
      setGitName("");
      setGitBranch("");
      setBanner(`Cloned and analyzed "${created.name}".`);
      await loadRepos();
    } catch (err: any) {
      setError(err.message || "Git clone failed.");
    } finally {
      setCloning(false);
    }
  };

  const handleAnalyze = async (id: number) => {
    setAnalyzingId(id);
    setError(null);
    try {
      await api.analyzeRepository(id);
      await loadRepos();
    } catch (err: any) {
      setError(err.message || "Analysis failed.");
    } finally {
      setAnalyzingId(null);
    }
  };

  const handleDelete = async (id: number, name: string) => {
    if (!confirm(`Delete repository "${name}" and its generated tasks?`)) return;
    try {
      await api.deleteRepository(id);
      await loadRepos();
    } catch (err: any) {
      setError(err.message || "Delete failed.");
    }
  };

  const handleLoadSample = async () => {
    setError(null);
    try {
      const sample = await api.loadSampleRepository();
      setBanner(`Sample repository "${sample.name}" is ready.`);
      await loadRepos();
    } catch (err: any) {
      setError(err.message || "Failed to load sample repository.");
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}
      {banner && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          {banner}
        </div>
      )}

      {/* Ingestion Forms */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Upload ZIP */}
        <form onSubmit={handleUpload} className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-500/20 text-blue-400">
              <Archive className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Upload Repository ZIP</h2>
              <p className="text-xs text-slate-400">
                Path-traversal protected extraction & automatic AST/framework scan
              </p>
            </div>
          </div>

          <div className="space-y-3">
            <label className="block rounded-xl border border-dashed border-blue-500/35 bg-[#070B18]/60 p-4 text-center cursor-pointer hover:border-cyan-400/50 transition">
              <Upload className="mx-auto h-6 w-6 text-cyan-400" />
              <span className="mt-2 block text-xs font-medium text-slate-300">
                {zipFile ? `${zipFile.name} (${(zipFile.size / 1024).toFixed(1)} KB)` : "Choose a .zip repository archive"}
              </span>
              <input
                type="file"
                accept=".zip"
                className="hidden"
                onChange={(e) => setZipFile(e.target.files?.[0] || null)}
              />
            </label>
            <input
              type="text"
              value={zipName}
              onChange={(e) => setZipName(e.target.value)}
              placeholder="Custom repository name (optional)"
              className="w-full rounded-xl border border-blue-500/20 bg-[#070B18]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400/50"
            />
          </div>

          <button
            type="submit"
            disabled={!zipFile || uploading}
            className="glow-button inline-flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-45"
          >
            {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
            {uploading ? "Uploading & Analyzing..." : "Upload & Analyze Repository"}
          </button>
        </form>

        {/* Clone Git Repository */}
        <form onSubmit={handleClone} className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-500/20 text-purple-400">
              <Globe className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Clone Git Repository</h2>
              <p className="text-xs text-slate-400">
                Validated HTTPS Git URL with commit hash & branch tracking
              </p>
            </div>
          </div>

          <div className="space-y-3">
            <input
              type="url"
              value={gitUrl}
              onChange={(e) => setGitUrl(e.target.value)}
              placeholder="https://github.com/organization/repository.git"
              required
              className="w-full rounded-xl border border-blue-500/20 bg-[#070B18]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400/50"
            />
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <input
                type="text"
                value={gitName}
                onChange={(e) => setGitName(e.target.value)}
                placeholder="Display name (optional)"
                className="rounded-xl border border-blue-500/20 bg-[#070B18]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400/50"
              />
              <input
                type="text"
                value={gitBranch}
                onChange={(e) => setGitBranch(e.target.value)}
                placeholder="Branch (default HEAD)"
                className="rounded-xl border border-blue-500/20 bg-[#070B18]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400/50"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={!gitUrl.trim() || cloning}
            className="glow-button inline-flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-45"
          >
            {cloning ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitBranch className="h-4 w-4" />}
            {cloning ? "Cloning & Analyzing..." : "Clone & Analyze Repository"}
          </button>
        </form>
      </div>

      {/* Repository List */}
      <div className="glass-panel rounded-2xl p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white">Registered Repositories ({repos.length})</h2>
            <p className="text-xs text-slate-400">
              Inspect metadata, starting commits, build/test commands, or trigger re-analysis
            </p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleLoadSample}
              className="inline-flex items-center gap-1.5 rounded-xl border border-purple-500/30 bg-purple-500/10 px-3.5 py-2 text-xs font-semibold text-purple-200 hover:bg-purple-500/20"
            >
              <Box className="h-3.5 w-3.5" /> Ensure Sample Repo
            </button>
            <button
              onClick={loadRepos}
              className="inline-flex items-center gap-1.5 rounded-xl border border-blue-500/25 bg-white/5 px-3 py-2 text-xs text-slate-200 hover:bg-white/10"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </button>
          </div>
        </div>

        {loading ? (
          <div className="py-10 text-center text-sm text-slate-400">Loading repositories...</div>
        ) : repos.length === 0 ? (
          <div className="py-10 text-center text-sm text-slate-400">
            No repositories found. Upload a ZIP, clone a Git repository, or load the sample repository.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            {repos.map((r) => (
              <div
                key={r.id}
                className="glass-card flex flex-col justify-between rounded-2xl p-5"
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="text-base font-bold text-white">{r.name}</h3>
                        {r.is_sample && (
                          <span className="rounded-md border border-purple-500/35 bg-purple-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-purple-300">
                            Sample Demo
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 truncate text-xs text-slate-400">
                        {r.source_type.toUpperCase()} · {r.source_location}
                      </p>
                    </div>
                    <StatusBadge status={r.analysis_status} />
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-2.5 text-xs sm:grid-cols-3">
                    <div className="rounded-lg bg-white/[0.03] p-2.5">
                      <span className="text-slate-400 block text-[10px] uppercase">Language</span>
                      <span className="font-semibold text-cyan-300">{r.language || "Unknown"}</span>
                    </div>
                    <div className="rounded-lg bg-white/[0.03] p-2.5">
                      <span className="text-slate-400 block text-[10px] uppercase">Framework</span>
                      <span className="font-semibold text-slate-200">{r.framework || "None"}</span>
                    </div>
                    <div className="rounded-lg bg-white/[0.03] p-2.5">
                      <span className="text-slate-400 block text-[10px] uppercase">Dependencies</span>
                      <span className="font-semibold text-slate-200">
                        {r.dependencies?.length || 0} ({r.package_manager || "N/A"})
                      </span>
                    </div>
                    <div className="rounded-lg bg-white/[0.03] p-2.5">
                      <span className="text-slate-400 block text-[10px] uppercase">Branch</span>
                      <span className="inline-flex items-center gap-1 font-mono text-slate-200">
                        <GitBranch className="h-3 w-3 text-blue-400" />
                        {r.current_branch || "N/A"}
                      </span>
                    </div>
                    <div className="rounded-lg bg-white/[0.03] p-2.5">
                      <span className="text-slate-400 block text-[10px] uppercase">Commit</span>
                      <span className="inline-flex items-center gap-1 font-mono text-slate-200">
                        <GitCommit className="h-3 w-3 text-purple-400" />
                        {r.starting_commit ? r.starting_commit.slice(0, 8) : "Snapshot"}
                      </span>
                    </div>
                    <div className="rounded-lg bg-white/[0.03] p-2.5">
                      <span className="text-slate-400 block text-[10px] uppercase">Version</span>
                      <span className="inline-flex items-center gap-1 font-mono text-slate-200">
                        <Package className="h-3 w-3 text-emerald-400" />
                        {r.repository_version || "N/A"}
                      </span>
                    </div>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-slate-400">
                    <span>
                      Build: <code className="text-slate-200">{r.build_command || "Not detected"}</code>
                    </span>
                    <span>·</span>
                    <span>
                      Test: <code className="text-slate-200">{r.test_command || "Not detected"}</code>
                    </span>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-end gap-2 border-t border-blue-500/15 pt-3">
                  <button
                    onClick={() => handleAnalyze(r.id)}
                    disabled={analyzingId === r.id}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-blue-500/30 bg-blue-500/10 px-3 py-1.5 text-xs font-medium text-blue-200 hover:bg-blue-500/20"
                  >
                    {analyzingId === r.id ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <RefreshCw className="h-3.5 w-3.5" />
                    )}
                    Re-analyze
                  </button>
                  <button
                    onClick={() => navigate(`/analysis?repo=${r.id}`)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
                  >
                    <Microscope className="h-3.5 w-3.5" /> Explore Analysis
                  </button>
                  <button
                    onClick={() => navigate(`/generator?repo=${r.id}`)}
                    className="glow-button inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold text-white"
                  >
                    Generate Task
                  </button>
                  <button
                    onClick={() => handleDelete(r.id, r.name)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 bg-rose-500/10 px-2.5 py-1.5 text-xs text-rose-300 hover:bg-rose-500/20"
                    title="Delete repository"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
