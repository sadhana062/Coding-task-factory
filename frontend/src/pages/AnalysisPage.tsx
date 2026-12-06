import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  ChevronDown,
  ChevronRight,
  FileCode2,
  Folder,
  FolderOpen,
  GitCommit,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { api } from "../services/api";
import { Repository, TreeNode } from "../types";
import { StatusBadge } from "../components/StatusBadge";

const TreeBranch: React.FC<{ node: TreeNode; depth?: number }> = ({ node, depth = 0 }) => {
  const [open, setOpen] = useState(depth < 2);
  const isDir = node.type === "dir";

  return (
    <div>
      <div
        onClick={() => isDir && setOpen(!open)}
        className={`flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs ${
          isDir ? "cursor-pointer hover:bg-white/5 text-slate-200 font-medium" : "text-slate-300"
        }`}
        style={{ paddingLeft: `${depth * 14 + 8}px` }}
      >
        {isDir ? (
          <>
            {open ? (
              <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
            )}
            {open ? (
              <FolderOpen className="h-3.5 w-3.5 text-cyan-400" />
            ) : (
              <Folder className="h-3.5 w-3.5 text-blue-400" />
            )}
          </>
        ) : (
          <>
            <span className="w-3.5" />
            <FileCode2
              className={`h-3.5 w-3.5 ${node.is_test ? "text-purple-400" : "text-slate-400"}`}
            />
          </>
        )}
        <span className="truncate">{node.name}</span>
        {node.is_test && (
          <span className="ml-auto rounded bg-purple-500/20 px-1.5 py-0.5 text-[10px] text-purple-300">
            test
          </span>
        )}
        {node.language && !node.is_test && (
          <span className="ml-auto text-[10px] text-slate-500">{node.language}</span>
        )}
      </div>
      {isDir && open && node.children && (
        <div>
          {node.children.map((child) => (
            <TreeBranch key={child.path} node={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
};

export const AnalysisPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [repos, setRepos] = useState<Repository[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [selectedRepo, setSelectedRepo] = useState<Repository | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    (async () => {
      const list = await api.listRepositories();
      setRepos(list);
      const qId = Number(searchParams.get("repo"));
      const initialId = list.find((r) => r.id === qId)?.id || list[0]?.id || null;
      setSelectedId(initialId);
      setLoading(false);
    })();
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setSelectedRepo(null);
      return;
    }
    setSearchParams({ repo: String(selectedId) }, { replace: true });
    api.getRepository(selectedId).then(setSelectedRepo).catch(() => setSelectedRepo(null));
  }, [selectedId]);

  const handleReanalyze = async () => {
    if (!selectedId) return;
    setRunning(true);
    try {
      const updated = await api.analyzeRepository(selectedId);
      setSelectedRepo(updated);
    } finally {
      setRunning(false);
    }
  };

  if (loading) {
    return <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">Loading analysis engine...</div>;
  }

  if (repos.length === 0) {
    return (
      <div className="glass-panel rounded-2xl p-8 text-center">
        <p className="text-sm text-slate-300">No repositories available to analyze.</p>
        <button
          onClick={() => navigate("/repositories")}
          className="glow-button mt-4 rounded-xl px-4 py-2 text-xs font-semibold text-white"
        >
          Upload or Clone Repository
        </button>
      </div>
    );
  }

  const analysis = selectedRepo?.analysis_data || {};
  const health = analysis.health || {};

  return (
    <div className="space-y-6">
      {/* Selector Bar */}
      <div className="glass-panel flex flex-wrap items-center justify-between gap-4 rounded-2xl p-5">
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Selected Repository
          </label>
          <select
            value={selectedId || ""}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="rounded-xl border border-blue-500/25 bg-[#070B18] px-3.5 py-2 text-sm text-white outline-none focus:border-cyan-400"
          >
            {repos.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name} ({r.language || "Unanalyzed"})
              </option>
            ))}
          </select>
          {selectedRepo && <StatusBadge status={selectedRepo.analysis_status} />}
        </div>

        <div className="flex gap-2.5">
          <button
            onClick={handleReanalyze}
            disabled={running}
            className="inline-flex items-center gap-2 rounded-xl border border-blue-500/30 bg-blue-500/10 px-4 py-2 text-xs font-semibold text-blue-200 hover:bg-blue-500/20"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${running ? "animate-spin" : ""}`} />
            {running ? "Analyzing..." : "Run Analysis"}
          </button>
          {selectedRepo && (
            <button
              onClick={() => navigate(`/generator?repo=${selectedRepo.id}`)}
              className="glow-button inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
            >
              <Sparkles className="h-3.5 w-3.5" /> Generate Task
            </button>
          )}
        </div>
      </div>

      {selectedRepo && (
        <>
          {/* Repository Health */}
          <div className="glass-card rounded-2xl p-6">
            <h2 className="text-base font-bold text-white">Repository Health</h2>
            <p className="mb-4 text-xs text-slate-400">
              Verified detection status across language, framework, dependencies, build, tests, and version
            </p>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
              {Object.entries(health).map(([key, item]) => (
                <div
                  key={key}
                  className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-3.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold capitalize text-white">
                      {key.replace(/_/g, " ")}
                    </span>
                    <StatusBadge status={item.status} />
                  </div>
                  <p className="mt-1.5 text-xs text-slate-400">{item.detail}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Explorer + Modules */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
            {/* Folder Tree Explorer */}
            <div className="glass-card rounded-2xl p-5 lg:col-span-2">
              <h3 className="text-sm font-bold text-white">Visual Repository Explorer</h3>
              <p className="mb-3 text-xs text-slate-400">
                {analysis.source_files?.length || 0} source files · {analysis.existing_tests?.length || 0} test files
              </p>
              <div className="max-h-[420px] overflow-y-auto rounded-xl border border-blue-500/15 bg-[#070B18]/70 p-2">
                {analysis.tree ? (
                  <TreeBranch node={analysis.tree} />
                ) : (
                  <div className="p-4 text-xs text-slate-400">No tree snapshot available.</div>
                )}
              </div>
            </div>

            {/* Detected Modules, Dependencies & Opportunities */}
            <div className="space-y-6 lg:col-span-3">
              <div className="glass-card rounded-2xl p-5">
                <h3 className="text-sm font-bold text-white">Detected Modules & Interfaces</h3>
                <p className="mb-3 text-xs text-slate-400">
                  Classes, functions, and API routes extracted from source code
                </p>
                <div className="max-h-56 space-y-2.5 overflow-y-auto pr-1">
                  {(analysis.modules || []).length === 0 ? (
                    <p className="text-xs text-slate-400">No parsed module symbols found.</p>
                  ) : (
                    (analysis.modules || []).map((mod) => (
                      <div
                        key={mod.file}
                        className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-3 text-xs"
                      >
                        <div className="flex items-center justify-between">
                          <code className="font-semibold text-cyan-300">{mod.file}</code>
                          <span className="text-[11px] text-slate-400">{mod.language}</span>
                        </div>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {mod.classes.map((c) => (
                            <span
                              key={c.name}
                              className="rounded bg-purple-500/15 px-2 py-0.5 font-mono text-[11px] text-purple-200"
                            >
                              class {c.name}
                            </span>
                          ))}
                          {mod.functions.map((f) => (
                            <span
                              key={f.name}
                              className="rounded bg-blue-500/15 px-2 py-0.5 font-mono text-[11px] text-blue-200"
                            >
                              {f.name}()
                            </span>
                          ))}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Feature Extension Opportunities */}
              <div className="glass-card rounded-2xl p-5">
                <h3 className="text-sm font-bold text-white">Feature Extension Opportunities</h3>
                <p className="mb-3 text-xs text-slate-400">
                  Realistic coding task extension points grounded in analyzed modules
                </p>
                <div className="space-y-2.5">
                  {(analysis.extension_opportunities || []).slice(0, 4).map((opp, idx) => (
                    <div
                      key={idx}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-blue-500/15 bg-white/[0.02] p-3"
                    >
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-white">
                          <code className="text-cyan-300">{opp.module}</code> · {opp.symbol}
                        </div>
                        <p className="mt-0.5 text-[11px] text-slate-400">{opp.reason}</p>
                      </div>
                      <button
                        onClick={() =>
                          navigate(
                            `/generator?repo=${selectedRepo.id}&module=${encodeURIComponent(opp.module)}`
                          )
                        }
                        className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
                      >
                        Use Module
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Dependencies & Git History */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="glass-card rounded-2xl p-5">
              <h3 className="text-sm font-bold text-white">
                Dependencies ({selectedRepo.dependencies?.length || 0})
              </h3>
              <div className="mt-3 flex max-h-48 flex-wrap gap-2 overflow-y-auto">
                {(selectedRepo.dependencies || []).length === 0 ? (
                  <p className="text-xs text-slate-400">No dependencies declared in manifest.</p>
                ) : (
                  selectedRepo.dependencies.map((d, i) => (
                    <span
                      key={i}
                      className="rounded-lg border border-blue-500/20 bg-white/[0.03] px-2.5 py-1 font-mono text-xs text-slate-200"
                    >
                      {d.name} <span className="text-slate-400">{d.version}</span>
                    </span>
                  ))
                )}
              </div>
            </div>

            <div className="glass-card rounded-2xl p-5">
              <h3 className="text-sm font-bold text-white">Git Commit History</h3>
              <div className="mt-3 max-h-48 space-y-2 overflow-y-auto">
                {(analysis.commit_history || []).length === 0 ? (
                  <p className="text-xs text-slate-400">
                    No Git history found (ZIP upload without .git directory). Snapshot SHA-256:{" "}
                    <code className="text-cyan-300">{analysis.snapshot_sha256?.slice(0, 16)}</code>
                  </p>
                ) : (
                  (analysis.commit_history || []).map((c) => (
                    <div
                      key={c.hash}
                      className="flex items-start justify-between gap-3 rounded-lg bg-white/[0.02] p-2.5 text-xs"
                    >
                      <div className="flex items-start gap-2 min-w-0">
                        <GitCommit className="mt-0.5 h-3.5 w-3.5 shrink-0 text-purple-400" />
                        <div className="min-w-0">
                          <p className="truncate font-medium text-slate-200">{c.message}</p>
                          <p className="text-[11px] text-slate-400">{c.author}</p>
                        </div>
                      </div>
                      <code className="shrink-0 font-mono text-[11px] text-cyan-400">
                        {c.short_hash}
                      </code>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
